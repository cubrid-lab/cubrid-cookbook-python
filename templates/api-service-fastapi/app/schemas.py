from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator


class CategoryBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    val: Optional[str] = Field(default=None, max_length=255)


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    val: Optional[str] = Field(default=None, max_length=255)

    @field_validator("name", mode="before")
    @classmethod
    def reject_explicit_null(cls, value: object, info: ValidationInfo) -> object:
        # Omitted fields keep the None default without validation, so a
        # None here was sent explicitly for a non-nullable column.
        if value is None:
            raise ValueError(f"{info.field_name} must not be null")
        return value


class CategoryRead(CategoryBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class ItemBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    val: Optional[str] = Field(default=None, max_length=255)
    cnt: int = Field(default=0, ge=0)
    file_data: Optional[str] = None
    category_id: int = Field(gt=0)


class ItemCreate(ItemBase):
    pass


class ItemUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    val: Optional[str] = Field(default=None, max_length=255)
    cnt: Optional[int] = Field(default=None, ge=0)
    file_data: Optional[str] = None
    category_id: Optional[int] = Field(default=None, gt=0)

    @field_validator("name", "cnt", "category_id", mode="before")
    @classmethod
    def reject_explicit_null(cls, value: object, info: ValidationInfo) -> object:
        if value is None:
            raise ValueError(f"{info.field_name} must not be null")
        return value


class ItemRead(ItemBase):
    id: int
    category: CategoryRead

    model_config = ConfigDict(from_attributes=True)
