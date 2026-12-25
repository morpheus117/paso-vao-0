"""Contrato público del inventario. Rechaza asignaciones ambiguas al arrancar."""

from pathlib import Path
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

Key = Annotated[str, Field(pattern=r"^[A-Za-z0-9._:-]{1,96}$")]


class Entry(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, allow_inf_nan=False, str_strip_whitespace=True
    )
    route: Literal["A6-IN", "A6-OUT", "GR-UP", "GR-DOWN", "C58-IN", "C58-OUT"]
    id: Key
    label: str = Field(min_length=1, max_length=120)
    panels: list[Key] = Field(min_length=1)
    revision: Key
    validated: bool
    coordinatesVerified: bool = False
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def check(self):
        if len(set(self.panels)) != len(self.panels):
            raise ValueError("Panel repetido")
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Coordenadas incompletas")
        if self.coordinatesVerified and (not self.validated or self.latitude is None):
            raise ValueError("Geometría no validada")
        return self


schema = TypeAdapter(list[Entry])


def validate_inventory(data):
    result = {}
    assigned = set()
    for e in schema.validate_json(data):
        key = (e.route, e.id)
        panels = {(e.route, p) for p in e.panels}
        if key in result or assigned & panels:
            raise ValueError("Acceso duplicado o panel ambiguo en el sentido")
        assigned.update(panels)
        result[key] = e.model_dump()
    return result


def load_inventory():
    return validate_inventory(Path(__file__).with_name("inventory.json").read_bytes())


if __name__ == "__main__":
    print(len(load_inventory()), "entradas estructuralmente válidas")
