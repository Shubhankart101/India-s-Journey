resource "azurerm_cognitive_account" "openai" {
  name                = var.name
  location            = var.location
  resource_group_name = var.resource_group_name
  kind                = "OpenAI"
  sku_name            = "S0"

  custom_subdomain_name = var.name

  tags = var.tags
}

resource "azurerm_cognitive_deployment" "chat" {
  name                 = var.deployment_name
  cognitive_account_id = azurerm_cognitive_account.openai.id

  model {
    format  = "OpenAI"
    name    = "gpt-4.1-mini"
    version = "2025-04-14"
  }

  # Hard throughput ceiling (thousands of tokens per minute) so a traffic spike cannot run up the bill.
  # GlobalStandard because this subscription has no regional Standard quota for gpt-4.1-mini.
  scale {
    type     = "GlobalStandard"
    capacity = var.capacity_k_tpm
  }
}
