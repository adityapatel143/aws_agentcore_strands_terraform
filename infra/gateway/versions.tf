terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 6.74, < 7.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.7"
    }
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

# Credentials and Region come from AWS_PROFILE / your AWS profile, the same as
# the AgentCore CLI, so every tool in the playlist targets one account and Region.
provider "aws" {
  default_tags {
    tags = { project = "agentcore-playlist", episode = "03-gateway" }
  }
}
