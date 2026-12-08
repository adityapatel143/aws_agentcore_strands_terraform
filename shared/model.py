"""Common Bedrock model configuration for the local Strands agents."""

import os

from strands.models import BedrockModel

from shared import config

# Amazon Nova Pro through the US cross-Region (geo) inference profile.
DEFAULT_MODEL_ID = "us.amazon.nova-pro-v1:0"


def bedrock_model() -> BedrockModel:
    return BedrockModel(
        model_id=os.getenv("BEDROCK_MODEL_ID") or DEFAULT_MODEL_ID,
        region_name=config.region(),
    )
