
from decimal import Decimal
from datetime import datetime, time
from pydantic import BaseModel, Field, field_validator, EmailStr, model_validator


class ServiceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    preis: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2
    )
    dauer_minuten: int = Field(gt=0, le=1440)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Name darf nicht leer sein")

        return value


class ServiceUpdate(ServiceCreate):
    pass


class ServiceOut(ServiceCreate):
    id: int


from datetime import datetime, time
from pydantic import BaseModel, Field, EmailStr, model_validator


# ======================================
# MITARBEITER
# ======================================

class MitarbeiterCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr | None = None


class MitarbeiterUpdate(MitarbeiterCreate):
    aktiv: bool = True


class MitarbeiterOut(MitarbeiterUpdate):
    id: int


# ======================================
# MITARBEITER - SERVICES
# ======================================

class MitarbeiterServiceCreate(BaseModel):
    mitarbeiter_id: int = Field(gt=0)
    service_id: int = Field(gt=0)


# ======================================
# ARBEITSZEITEN
# ======================================

class ArbeitszeitCreate(BaseModel):
    mitarbeiter_id: int = Field(gt=0)
    wochentag: int = Field(ge=1, le=7)
    startzeit: time
    endzeit: time

    @model_validator(mode="after")
    def validate_zeit(self):
        if self.startzeit >= self.endzeit:
            raise ValueError(
                "Endzeit muss nach Startzeit liegen"
            )
        return self


class ArbeitszeitOut(ArbeitszeitCreate):
    id: int


# ======================================
# ABWESENHEITEN
# ======================================

class AbwesenheitCreate(BaseModel):
    mitarbeiter_id: int = Field(gt=0)
    start_at: datetime
    ende_at: datetime
    grund: str | None = Field(
        default=None,
        max_length=255
    )

    @model_validator(mode="after")
    def validate_zeitraum(self):
        if self.start_at >= self.ende_at:
            raise ValueError(
                "Ende muss nach Beginn liegen"
            )
        return self


class AbwesenheitOut(AbwesenheitCreate):
    id: int


# Gastkontakte sind neue Datensätze, keine verifizierten Kundenkonten.
class KundeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr = Field(max_length=150)

    @field_validator('name')
    @classmethod
    def validate_customer_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError('Bitte einen Namen eingeben')
        return value


class KundeCreated(BaseModel):
    id: int
