from dataclasses import dataclass
from typing import Optional
from .trip_progress import STAGE_STATUS_LABELS, VALID_STAGE_STATUSES


@dataclass
class DepartureStage:
    departure_id: int
    package_destination_id: int
    stage_status: str = "pending"
    updated_at: Optional[str] = None
    updated_by_user_id: Optional[int] = None
    notes: str = ""
    id: Optional[int] = None
    visit_order: int = 0
    destination_name: str = ""
    destination_country: str = ""
    responsible_name: str = ""

    def __post_init__(self) -> None:
        self.departure_id = int(self.departure_id)
        self.package_destination_id = int(self.package_destination_id)
        self.stage_status = (self.stage_status or "pending").strip().lower()
        self.notes = (self.notes or "").strip()
        if self.updated_by_user_id is not None:
            self.updated_by_user_id = int(self.updated_by_user_id)
        self.validate()

    def validate(self) -> None:
        if self.departure_id <= 0:
            raise ValueError("El identificador de salida es obligatorio.")
        if self.package_destination_id <= 0:
            raise ValueError("El identificador de destino en el itinerario es obligatorio.")
        if self.stage_status not in VALID_STAGE_STATUSES:
            raise ValueError(
                f"Estado de destino inválido: '{self.stage_status}'. Valores permitidos: {VALID_STAGE_STATUSES}."
            )

    @property
    def status_label(self) -> str:
        return STAGE_STATUS_LABELS.get(self.stage_status, self.stage_status.upper())


@dataclass
class DepartureStageLog:
    departure_id: int
    previous_status: str
    new_status: str
    updated_by_user_id: int
    package_destination_id: Optional[int] = None
    updated_at: Optional[str] = None
    notes: str = ""
    id: Optional[int] = None
    visit_order: Optional[int] = None
    destination_name: str = ""
    responsible_name: str = ""

    def __post_init__(self) -> None:
        self.departure_id = int(self.departure_id)
        self.updated_by_user_id = int(self.updated_by_user_id)
        self.previous_status = (self.previous_status or "").strip().lower()
        self.new_status = (self.new_status or "").strip().lower()
        self.notes = (self.notes or "").strip()
        if self.package_destination_id is not None:
            self.package_destination_id = int(self.package_destination_id)
        if self.departure_id <= 0:
            raise ValueError("El identificador de salida es obligatorio en la bitácora.")
        if self.updated_by_user_id <= 0:
            raise ValueError("El usuario responsable es obligatorio en la bitácora.")

    @property
    def previous_label(self) -> str:
        return STAGE_STATUS_LABELS.get(self.previous_status, self.previous_status.upper())

    @property
    def new_label(self) -> str:
        return STAGE_STATUS_LABELS.get(self.new_status, self.new_status.upper())
