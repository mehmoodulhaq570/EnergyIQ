"""Small, dependency-free finance helpers."""

from __future__ import annotations


def npv(rate: float, cash_flows: list[float]) -> float:
    """cash_flows[0] is year 0 (today)."""
    return sum(cf / (1 + rate) ** year for year, cf in enumerate(cash_flows))


def irr(cash_flows: list[float]) -> float | None:
    """Internal rate of return by bisection, or None if the flows never break even."""
    lo, hi = -0.99, 10.0
    f_lo, f_hi = npv(lo, cash_flows), npv(hi, cash_flows)
    if f_lo * f_hi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        f_mid = npv(mid, cash_flows)
        if abs(f_mid) < 1e-6:
            return mid
        if f_lo * f_mid < 0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return (lo + hi) / 2


def payback_years(cash_flows: list[float]) -> float | None:
    """Years until cumulative cash turns positive, interpolated within the year."""
    cumulative = cash_flows[0]
    for year in range(1, len(cash_flows)):
        previous = cumulative
        cumulative += cash_flows[year]
        if cumulative >= 0 and cash_flows[year] > 0:
            return round(year - 1 + (-previous / cash_flows[year]), 2)
    return None


def monthly_installment(principal: float, yearly_rate_percent: float, years: int) -> float:
    n = years * 12
    if principal <= 0:
        return 0.0
    r = yearly_rate_percent / 100 / 12
    if r == 0:
        return principal / n
    return principal * r * (1 + r) ** n / ((1 + r) ** n - 1)
