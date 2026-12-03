import json
import urllib.error
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from indicators.ai import agent, budget, llm, tools
from indicators.models import AiUsage

from .fixtures import load_sample

ENABLED = dict(AZURE_OPENAI_ENDPOINT='https://example.openai.azure.com', AZURE_OPENAI_API_KEY='test-key')


def tool_reply(name, args, call_id='call_1', prompt=1000, completion=50):
    call = {'id': call_id, 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args)}}
    return {'message': {'role': 'assistant', 'content': None, 'tool_calls': [call]},
            'prompt_tokens': prompt, 'completion_tokens': completion}


def text_reply(text, prompt=1200, completion=80):
    return {'message': {'role': 'assistant', 'content': text}, 'prompt_tokens': prompt, 'completion_tokens': completion}


class ToolTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        load_sample()

    def test_search_ranks_title_matches_and_skips_non_live_indicators(self):
        keys = [row['key'] for row in tools.search_indicators('gdp growth')['results']]
        self.assertEqual(keys[0], 'gdp_growth')
        self.assertNotIn('pending_series', [row['key'] for row in tools.search_indicators('pending official')['results']])

    def test_search_with_no_usable_terms_is_empty(self):
        self.assertEqual(tools.search_indicators('?! a')['results'], [])

    def test_get_series_returns_recent_points_and_metadata(self):
        result = tools.get_series('gdp_growth')
        self.assertEqual(result['key'], 'gdp_growth')
        self.assertTrue(result['truncated'])
        self.assertEqual(len(result['points']), tools.MAX_POINTS)
        self.assertEqual(result['points'][-1][0], '2024')
        self.assertEqual(result['unit'], '%')

    def test_get_series_skips_non_numeric_values_and_reports_unknown_keys(self):
        self.assertEqual([label for label, _ in tools.get_series('exports_usd')['points']], ['2022', '2023'])
        self.assertIn('Unknown indicator key', tools.get_series('nope')['error'])
        self.assertIn('error', tools.get_series(None))

    def test_series_stats(self):
        stats = tools.series_stats('exports_usd')
        self.assertEqual(stats['first']['period'], '2022')
        self.assertEqual(stats['latest']['period'], '2023')
        self.assertAlmostEqual(stats['change_pct'], -4.2222, places=3)
        self.assertIn('error', tools.series_stats('pending_series'))

    def test_correlate_needs_enough_shared_periods(self):
        self.assertIsNone(tools.correlate('gdp_growth', 'exports_usd')['r_levels'])
        same = tools.correlate('gdp_growth', 'gdp_growth')
        self.assertEqual(same['r_levels'], 1.0)
        self.assertEqual(same['shared_periods'], 64)
        self.assertIn('error', tools.correlate('gdp_growth', 'missing'))

    def test_run_tool_handles_bad_input(self):
        self.assertIn('error', tools.run_tool('get_series', 'not json')[0])
        self.assertIn('error', tools.run_tool('get_series', '[1]')[0])
        self.assertIn('Unknown tool', tools.run_tool('drop_database', '{}')[0]['error'])
        result, used = tools.run_tool('correlate', json.dumps({'key_a': 'gdp_growth', 'key_b': 'exports_usd'}))
        self.assertEqual(used, ['gdp_growth', 'exports_usd'])

    def test_tool_output_is_size_capped(self):
        self.assertLessEqual(len(tools.serialize({'x': 'y' * 20000})), tools.MAX_TOOL_CHARS)


@override_settings(**ENABLED)
class AgentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        load_sample()
        cls.user = get_user_model().objects.create_user('asha', 'asha@example.com')

    def setUp(self):
        cache.clear()

    def test_agent_calls_tools_then_answers_with_citations_and_records_cost(self):
        replies = [tool_reply('get_series', {'key': 'gdp_growth'}), text_reply('GDP growth was 8% in 2024 [gdp_growth].')]
        with patch.object(llm, 'chat', side_effect=replies) as chat:
            result = agent.ask(self.user, 'How did GDP growth change?')
        self.assertEqual(chat.call_count, 2)
        self.assertIn('[gdp_growth]', result['answer'])
        self.assertEqual([item['key'] for item in result['citations']], ['gdp_growth'])
        self.assertEqual(result['steps'], [{'tool': 'get_series', 'args': {'key': 'gdp_growth'}}])
        self.assertFalse(result['cached'])
        usage = AiUsage.objects.get()
        self.assertEqual((usage.steps, usage.prompt_tokens, usage.completion_tokens), (2, 2200, 130))
        self.assertAlmostEqual(usage.cost_inr, budget.cost_inr(2200, 130))
        self.assertEqual(result['remaining_today'], 14)

    def test_tool_results_are_sent_back_to_the_model(self):
        replies = [tool_reply('series_stats', {'key': 'gdp_growth'}), text_reply('Done.')]
        with patch.object(llm, 'chat', side_effect=replies) as chat:
            agent.ask(self.user, 'Stats please')
        second_messages = chat.call_args_list[1].args[0]
        self.assertEqual(second_messages[-1]['role'], 'tool')
        self.assertEqual(second_messages[-1]['tool_call_id'], 'call_1')
        self.assertEqual(json.loads(second_messages[-1]['content'])['key'], 'gdp_growth')

    def test_scoped_keys_are_added_to_the_prompt(self):
        with patch.object(llm, 'chat', return_value=text_reply('ok')) as chat:
            agent.ask(self.user, 'Explain', ['gdp_growth', 'gdp_growth'])
        self.assertIn('gdp_growth', chat.call_args.args[0][1]['content'])

    def test_repeat_question_is_served_from_cache_without_cost(self):
        with patch.object(llm, 'chat', return_value=text_reply('Cached answer')) as chat:
            agent.ask(self.user, 'What is   inflation?')
            second = agent.ask(self.user, 'what is inflation?')
        self.assertEqual(chat.call_count, 1)
        self.assertTrue(second['cached'])
        self.assertEqual(AiUsage.objects.count(), 1)

    def test_agent_loop_is_bounded_and_forces_a_final_answer_without_tools(self):
        replies = [tool_reply('search_indicators', {'query': 'gdp'}, call_id=f'c{i}') for i in range(3)] + [text_reply('Final.')]
        with override_settings(AI_MAX_STEPS=4), patch.object(llm, 'chat', side_effect=replies) as chat:
            result = agent.ask(self.user, 'Loop?')
        self.assertEqual(chat.call_count, 4)
        self.assertIsNone(chat.call_args_list[-1].kwargs['tools'])
        self.assertIsNotNone(chat.call_args_list[0].kwargs['tools'])
        self.assertEqual(result['answer'], 'Final.')

    def test_extra_parallel_tool_calls_are_dropped(self):
        many = tool_reply('search_indicators', {'query': 'gdp'})
        many['message']['tool_calls'] = many['message']['tool_calls'] * 5
        for index, call in enumerate(many['message']['tool_calls']):
            call['id'] = f'c{index}'
        with patch.object(llm, 'chat', side_effect=[many, text_reply('ok')]) as chat:
            agent.ask(self.user, 'Many calls')
        sent = chat.call_args_list[1].args[0]
        self.assertEqual(len(sent[2]['tool_calls']), agent.MAX_TOOL_CALLS_PER_STEP)
        self.assertEqual(len([m for m in sent if m['role'] == 'tool']), agent.MAX_TOOL_CALLS_PER_STEP)

    def test_unknown_tool_does_not_break_the_loop(self):
        replies = [tool_reply('delete_everything', {}), text_reply('Could not.')]
        with patch.object(llm, 'chat', side_effect=replies):
            self.assertEqual(agent.ask(self.user, 'Bad tool')['answer'], 'Could not.')

    def test_daily_limit_blocks_before_calling_the_model(self):
        AiUsage.objects.bulk_create([AiUsage(user=self.user) for _ in range(15)])
        with patch.object(llm, 'chat') as chat:
            with self.assertRaises(budget.AiUnavailable) as raised:
                agent.ask(self.user, 'One too many')
        self.assertEqual(raised.exception.status, 429)
        chat.assert_not_called()

    def test_monthly_budget_blocks_before_calling_the_model(self):
        other = get_user_model().objects.create_user('ravi', 'ravi@example.com')
        AiUsage.objects.create(user=other, cost_inr=500)
        with patch.object(llm, 'chat') as chat:
            with self.assertRaises(budget.AiUnavailable) as raised:
                agent.ask(self.user, 'Over budget')
        self.assertEqual(raised.exception.status, 429)
        chat.assert_not_called()

    def test_budget_is_rechecked_between_steps_and_partial_usage_is_recorded(self):
        replies = [tool_reply('get_series', {'key': 'gdp_growth'}, prompt=500_000, completion=0)]
        with override_settings(AI_MONTHLY_BUDGET_INR=1.0), patch.object(llm, 'chat', side_effect=replies) as chat:
            with self.assertRaises(budget.AiUnavailable) as raised:
                agent.ask(self.user, 'Expensive')
        self.assertEqual(raised.exception.status, 429)
        self.assertEqual(chat.call_count, 1)
        self.assertEqual(AiUsage.objects.get().prompt_tokens, 500_000)

    def test_failed_model_call_is_not_cached_and_records_nothing(self):
        with patch.object(llm, 'chat', side_effect=budget.AiUnavailable(502, 'down')):
            with self.assertRaises(budget.AiUnavailable):
                agent.ask(self.user, 'Will fail')
        self.assertEqual(AiUsage.objects.count(), 0)

    def test_empty_answer_is_an_error(self):
        with patch.object(llm, 'chat', return_value=text_reply('')):
            with self.assertRaises(budget.AiUnavailable):
                agent.ask(self.user, 'Silence')

    @override_settings(AZURE_OPENAI_ENDPOINT='', AZURE_OPENAI_API_KEY='')
    def test_disabled_when_not_configured(self):
        with self.assertRaises(budget.AiUnavailable) as raised:
            agent.ask(self.user, 'Anything')
        self.assertEqual(raised.exception.status, 503)


class LlmClientTests(TestCase):
    @override_settings(**ENABLED)
    def test_http_errors_become_unavailable(self):
        error = urllib.error.HTTPError('https://x', 429, 'busy', {}, None)
        with patch('urllib.request.urlopen', side_effect=error):
            with self.assertRaises(budget.AiUnavailable) as raised:
                llm.chat([{'role': 'user', 'content': 'hi'}])
        self.assertEqual(raised.exception.status, 503)

    @override_settings(**ENABLED)
    def test_network_errors_become_bad_gateway(self):
        with patch('urllib.request.urlopen', side_effect=urllib.error.URLError('offline')):
            with self.assertRaises(budget.AiUnavailable) as raised:
                llm.chat([{'role': 'user', 'content': 'hi'}])
        self.assertEqual(raised.exception.status, 502)

    @override_settings(**ENABLED)
    def test_parses_message_and_usage_and_sends_key_in_header(self):
        body = {'choices': [{'message': {'role': 'assistant', 'content': 'hello'}}],
                'usage': {'prompt_tokens': 11, 'completion_tokens': 3}}
        response = MagicMock()
        response.read.return_value = json.dumps(body).encode()
        response.__enter__.return_value = response
        with patch('urllib.request.urlopen', return_value=response) as opened:
            result = llm.chat([{'role': 'user', 'content': 'hi'}], tools=tools.TOOL_SPECS)
        request = opened.call_args.args[0]
        self.assertEqual(request.get_header('Api-key'), 'test-key')
        self.assertIn('/deployments/gpt-4.1-mini/chat/completions', request.full_url)
        self.assertEqual(json.loads(request.data)['tool_choice'], 'auto')
        self.assertEqual((result['prompt_tokens'], result['completion_tokens']), (11, 3))
        self.assertEqual(result['message']['content'], 'hello')


class AiApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        load_sample()
        cls.user = get_user_model().objects.create_user('asha', 'asha@example.com')

    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def test_status_is_public_and_reports_disabled_without_credentials(self):
        data = self.client.get('/api/ai/status/').json()
        self.assertEqual(data, {'enabled': False, 'available': True, 'daily_limit': 15, 'remaining_today': None})

    @override_settings(**ENABLED)
    def test_status_shows_remaining_questions_for_signed_in_users(self):
        AiUsage.objects.create(user=self.user)
        self.client.force_login(self.user)
        data = self.client.get('/api/ai/status/').json()
        self.assertTrue(data['enabled'])
        self.assertEqual(data['remaining_today'], 14)

    @override_settings(**ENABLED)
    def test_status_reports_exhausted_budget(self):
        AiUsage.objects.create(user=self.user, cost_inr=999)
        self.assertFalse(self.client.get('/api/ai/status/').json()['available'])

    def test_ask_requires_sign_in(self):
        response = self.client.post('/api/ai/ask/', {'question': 'hi'}, format='json')
        self.assertIn(response.status_code, (401, 403))

    def test_ask_is_disabled_without_credentials(self):
        self.client.force_login(self.user)
        response = self.client.post('/api/ai/ask/', {'question': 'hi'}, format='json')
        self.assertEqual(response.status_code, 503)

    @override_settings(**ENABLED)
    def test_ask_validates_input(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.post('/api/ai/ask/', {}, format='json').status_code, 400)
        self.assertEqual(self.client.post('/api/ai/ask/', {'question': 'x' * 401}, format='json').status_code, 400)
        too_many = {'question': 'ok', 'keys': ['a', 'b', 'c', 'd', 'e']}
        self.assertEqual(self.client.post('/api/ai/ask/', too_many, format='json').status_code, 400)
        bad_key = {'question': 'ok', 'keys': ['not a slug!']}
        self.assertEqual(self.client.post('/api/ai/ask/', bad_key, format='json').status_code, 400)

    @override_settings(**ENABLED)
    def test_ask_returns_an_answer(self):
        self.client.force_login(self.user)
        with patch.object(llm, 'chat', return_value=text_reply('Short answer.')):
            response = self.client.post('/api/ai/ask/', {'question': 'Hello?', 'keys': ['gdp_growth']}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['answer'], 'Short answer.')
        self.assertEqual(response.json()['remaining_today'], 14)

    @override_settings(**ENABLED, AI_USER_DAILY_LIMIT=1)
    def test_ask_maps_limits_to_429(self):
        self.client.force_login(self.user)
        AiUsage.objects.create(user=self.user)
        response = self.client.post('/api/ai/ask/', {'question': 'More?'}, format='json')
        self.assertEqual(response.status_code, 429)
        self.assertIn('Daily limit', response.json()['detail'])

    def test_api_index_lists_ai_endpoints(self):
        self.assertEqual(self.client.get('/api/').json()['endpoints']['ai'], ['/api/ai/status/', '/api/ai/ask/'])
