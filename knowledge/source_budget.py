"""Plan word budgets without repetition or automatic training approval."""
from fractions import Fraction


def balanced_budget(available, budget, weights):
    """Redistribute unused quotas across sources that still have capacity."""
    if set(available) != set(weights) or type(budget) is not int or budget < 0:
        raise ValueError("Invalid source set or budget")
    if any(type(n) is not int or n < 0 for n in available.values()):
        raise ValueError("Invalid capacity")
    if any(type(n) is not int or n <= 0 for n in weights.values()):
        raise ValueError("Expected positive integer weights")
    remaining = min(budget, sum(available.values()))
    active = sorted(available)
    plan = {}
    while active:
        denominator = sum(weights[k] for k in active)
        quota = {k: Fraction(remaining * weights[k], denominator) for k in active}
        capped = [k for k in active if available[k] <= quota[k]]
        if not capped:
            for key in active:
                plan[key] = int(quota[key])
            extra = remaining - sum(plan[k] for k in active)
            for key in sorted(active, key=lambda k: plan[k] - quota[k])[:extra]:
                plan[key] += 1
            break
        for key in capped:
            plan[key] = available[key]
            remaining -= available[key]
            active.remove(key)
    return plan
