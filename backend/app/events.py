
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_admin
from app.database import get_db
from app.models import Event
from app.schemas import EventCreate, EventResponse, EventUpdate


router = APIRouter(
    prefix="/api/events",
    tags=["Events"],
    dependencies=[Depends(get_current_user)],
)

ADMIN_REQUIRED = [Depends(require_admin)]


# Event helpers

def get_event_or_404(event_id: int, db: Session) -> Event:
    event = db.get(Event, event_id)

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    return event


def save_event(event: Event, db: Session) -> Event:
    db.add(event)
    db.commit()
    db.refresh(event)

    return event


def calculate_available_tickets(
    event: Event,
    new_total_tickets: int,
) -> int:
    reserved_tickets = (
        event.total_tickets - event.available_tickets
    )

    if new_total_tickets < reserved_tickets:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Capacity cannot be less than reserved tickets",
        )

    return new_total_tickets - reserved_tickets


# Read endpoints

@router.get(
    "",
    response_model=list[EventResponse],
    status_code=status.HTTP_200_OK,
)
def list_events(
    db: Session = Depends(get_db),
) -> list[Event]:
    return list(
        db.scalars(select(Event).order_by(Event.id)).all()
    )


@router.get(
    "/{event_id}",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
)
def get_event(
    event_id: int,
    db: Session = Depends(get_db),
) -> Event:
    return get_event_or_404(event_id, db)


# Admin mutation endpoints

@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=ADMIN_REQUIRED,
)
def create_event(
    data: EventCreate,
    db: Session = Depends(get_db),
) -> Event:
    event = Event(
        **data.model_dump(),
        available_tickets=data.total_tickets,
    )

    return save_event(event, db)


@router.put(
    "/{event_id}",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
    dependencies=ADMIN_REQUIRED,
)
def update_event(
    event_id: int,
    data: EventUpdate,
    db: Session = Depends(get_db),
) -> Event:
    event = get_event_or_404(event_id, db)

    available_tickets = calculate_available_tickets(
        event,
        data.total_tickets,
    )

    for field, value in data.model_dump().items():
        setattr(event, field, value)

    event.available_tickets = available_tickets

    return save_event(event, db)


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=ADMIN_REQUIRED,
    response_class=Response,
)
def delete_event(
    event_id: int,
    db: Session = Depends(get_db),
) -> Response:
    event = get_event_or_404(event_id, db)

    db.delete(event)
    db.commit()

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )
