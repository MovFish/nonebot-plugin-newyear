from typing import Literal, Union

from pydantic import BaseModel, Field


class Config(BaseModel):
    newyear_enable_groups: set[Union[int, Literal["all"]]] = Field(default_factory=set)
