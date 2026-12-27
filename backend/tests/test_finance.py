import pytest
from app.services.finance import irr, monthly_installment, npv, payback_years


def test_npv():
    assert npv(0.1, [-100, 110]) == pytest.approx(0)
    assert npv(0.0, [-100, 50, 60]) == pytest.approx(10)


def test_irr():
    assert irr([-100, 110]) == pytest.approx(0.10, abs=1e-6)
    assert irr([-1000, 300, 300, 300, 300, 300]) == pytest.approx(0.1524, abs=1e-3)
    assert irr([-100, -10]) is None


def test_payback():
    assert payback_years([-100, 50, 50, 50]) == 2.0
    assert payback_years([-100, 40, 40, 40]) == 2.5
    assert payback_years([-100, 10, 10]) is None


def test_installment():
    assert monthly_installment(100_000, 12, 1) == pytest.approx(8884.88, abs=0.01)
    assert monthly_installment(120_000, 0, 1) == pytest.approx(10_000)
