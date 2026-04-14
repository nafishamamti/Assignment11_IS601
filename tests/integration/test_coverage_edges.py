import uuid

import pytest

from app import database
from app.models.calculation import Calculation, Addition, Subtraction, Multiplication, Division
from app.models.user import User
from app.schemas.calculation import CalculationBase, CalculationType, CalculationUpdate


def test_get_db_yields_and_closes_session(monkeypatch):
    class FakeSession:
        def __init__(self):
            self.closed = False

        def close(self):
            self.closed = True

    fake_session = FakeSession()
    monkeypatch.setattr(database, "SessionLocal", lambda: fake_session)

    db_gen = database.get_db()
    yielded_session = next(db_gen)
    assert yielded_session is fake_session

    with pytest.raises(StopIteration):
        next(db_gen)

    assert fake_session.closed is True


def test_get_engine_returns_engine():
    engine = database.get_engine("sqlite:///:memory:")
    assert str(engine.url) == "sqlite:///:memory:"


def test_get_sessionmaker_binds_engine():
    engine = database.get_engine("sqlite:///:memory:")
    session_factory = database.get_sessionmaker(engine)
    assert session_factory.kw["bind"] is engine


def test_calculation_base_methods_unimplemented_and_repr():
    calc = Calculation(user_id=uuid.uuid4(), type="calculation", inputs=[1, 2])

    with pytest.raises(NotImplementedError, match="Subclasses must implement"):
        calc.get_result()

    calc_repr = repr(calc)
    assert "Calculation(type=calculation" in calc_repr


def test_addition_requires_at_least_two_inputs():
    calc = Addition(user_id=uuid.uuid4(), inputs=[1])
    with pytest.raises(ValueError, match="at least two numbers"):
        calc.get_result()


def test_non_list_inputs_raise_for_remaining_operations():
    user_id = uuid.uuid4()

    with pytest.raises(ValueError, match="Inputs must be a list"):
        Subtraction(user_id=user_id, inputs="bad-input").get_result()

    with pytest.raises(ValueError, match="Inputs must be a list"):
        Multiplication(user_id=user_id, inputs="bad-input").get_result()

    with pytest.raises(ValueError, match="Inputs must be a list"):
        Division(user_id=user_id, inputs="bad-input").get_result()


def test_user_repr_is_human_readable():
    user = User(username="alice", email="alice@example.com")
    assert repr(user) == "<User(username=alice, email=alice@example.com)>"


def test_calculation_base_model_validator_short_inputs_branch():
    calc = CalculationBase.model_construct(
        type=CalculationType.ADDITION,
        inputs=[1],
    )
    with pytest.raises(ValueError, match="At least two numbers are required"):
        calc.validate_inputs()


def test_calculation_update_model_validator_short_inputs_branch():
    update = CalculationUpdate.model_construct(inputs=[1])
    with pytest.raises(ValueError, match="At least two numbers are required"):
        update.validate_inputs()
