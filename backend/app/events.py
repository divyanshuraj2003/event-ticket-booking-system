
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


def get_event_or_404(
    event_id: int,
    db: Session,
) -> Event:
    event = db.get(Event, event_id)

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    return event


@router.get(
    "",
    response_model=list[EventResponse],
    status_code=status.HTTP_200_OK,
)
def list_events(
    db: Session = Depends(get_db),
):
    return db.scalars(
        select(Event).order_by(Event.id)
    ).all()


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


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def create_event(
    data: EventCreate,
    db: Session = Depends(get_db),
) -> Event:
    event = Event(
        **data.model_dump(),
        available_tickets=data.total_tickets,
    )

    db.add(event)
    db.commit()
    db.refresh(event)

    return event


@router.put(
    "/{event_id}",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_admin)],
)
def update_event(
    event_id: int,
    data: EventUpdate,
    db: Session = Depends(get_db),
) -> Event:
    event = get_event_or_404(event_id, db)

    reserved_tickets = (
        event.total_tickets - event.available_tickets
    )

    if data.total_tickets < reserved_tickets:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Capacity cannot be less than reserved tickets",
        )

    for field, value in data.model_dump().items():
        setattr(event, field, value)

    event.available_tickets = (
        data.total_tickets - reserved_tickets
    )

    db.commit()
    db.refresh(event)

    return event


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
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
