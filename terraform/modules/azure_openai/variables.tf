variable "name" {
  type        = string
  description = "Name of the Azure OpenAI Cognitive Account."
}

variable "resource_group_name" {
  type        = string
  description = "Name of the Resource Group."
}

variable "location" {
  type        = string
  description = "Azure Region (e.g. eastus, swedencentral, or southcentralus where OpenAI is available)."
  default     = "eastus"
}

variable "deployment_name" {
  type        = string
  description = "Deployment name for the chat model."
  default     = "gpt-4.1-mini"
}

variable "capacity_k_tpm" {
  type        = number
  description = "Throughput cap in thousands of tokens per minute."
  default     = 10
}

variable "tags" {
  type        = map(string)
  description = "Resource tags."
  default     = {}
}
