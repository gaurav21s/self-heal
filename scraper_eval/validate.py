from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation

from pydantic import BaseModel, Field, HttpUrl, ValidationError, field_validator


class Listing(BaseModel):
    title: str = Field(min_length=1)
    price: Decimal = Field(ge=0)
    published_at: date
    link: str = Field(min_length=1)

    @field_validator("price", mode="before")
    @classmethod
    def parse_price(cls, value: object) -> object:
        if isinstance(value, str):
            try:
                return Decimal(value.replace("$", "").replace(",", "").strip())
            except InvalidOperation as exc:
                raise ValueError("must be a currency amount") from exc
        return value


def validate_rows(rows: list[dict[str, object]]) -> tuple[list[Listing], list[dict[str, object]]]:
    if not rows:
        return [], [{"loc": ["rows"], "msg": "expected at least one listing", "type": "min_items"}]
    valid: list[Listing] = []
    errors: list[dict[str, object]] = []
    for index, row in enumerate(rows):
        try:
            valid.append(Listing.model_validate(row))
        except ValidationError as exc:
            errors.extend({"row": index, **error} for error in exc.errors())
    return valid, errors

