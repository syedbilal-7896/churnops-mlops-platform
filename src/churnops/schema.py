"""Shared prediction contract. Importing this module starts no service."""

from pydantic import BaseModel, ConfigDict, Field


class Customer(BaseModel):
    """Nine-month aggregates. Upper limits bound the benchmark input domain."""

    model_config = ConfigDict(extra="forbid", strict=True)
    call_failure: int = Field(ge=0, le=36)
    complains: int = Field(ge=0, le=1)
    subscription_length: int = Field(ge=3, le=47)
    charge_amount: int = Field(ge=0, le=10)
    seconds_of_use: int = Field(ge=0, le=17090)
    frequency_of_use: int = Field(ge=0, le=255)
    frequency_of_sms: int = Field(ge=0, le=522)
    distinct_called_numbers: int = Field(ge=0, le=97)
    tariff_plan: int = Field(ge=1, le=2)
