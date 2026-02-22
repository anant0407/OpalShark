from sqlmodel import Session, SQLModel, create_engine, select
from app.core.config import get_settings
from app.db.models import ADRRun
from app.models.responses import GenerateResponse


def get_engine():
    settings = get_settings()
    return create_engine(settings.database_url)


def init_db() -> None:
    SQLModel.metadata.create_all(get_engine())


def save_run(response: GenerateResponse) -> None:
    run = ADRRun(
        run_id=response.run_id,
        problem="",  # populated by caller
        adr_a=response.adr_a,
        adr_b=response.adr_b,
        verdict_json=response.verdict.model_dump_json(),
        recommendation=response.verdict.recommendation,
        model_used=response.metadata.model_used,
        total_duration_ms=response.metadata.total_duration_ms,
    )
    with Session(get_engine()) as session:
        session.add(run)
        session.commit()


def save_run_from_parts(
    run_id: str,
    problem: str,
    response: GenerateResponse,
) -> None:
    run = ADRRun(
        run_id=run_id,
        problem=problem,
        adr_a=response.adr_a,
        adr_b=response.adr_b,
        verdict_json=response.verdict.model_dump_json(),
        recommendation=response.verdict.recommendation,
        model_used=response.metadata.model_used,
        total_duration_ms=response.metadata.total_duration_ms,
    )
    with Session(get_engine()) as session:
        session.add(run)
        session.commit()


def get_run(run_id: str) -> ADRRun | None:
    with Session(get_engine()) as session:
        statement = select(ADRRun).where(ADRRun.run_id == run_id)
        return session.exec(statement).first()


def list_runs() -> list[ADRRun]:
    with Session(get_engine()) as session:
        statement = select(ADRRun).order_by(ADRRun.created_at.desc())
        return session.exec(statement).all()
