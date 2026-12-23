import pytest

from app.exceptions import ConflictError, NotFoundError, ValidationError


def test_delete_user_and_category_cascade(seeded):
    seeded.add_category_budget(1, 1, 10)
    seeded.add_purchase(1, 1, 5)
    assert seeded.delete_category(1)
    assert seeded.list_purchases(1) == []
    assert seeded.list_category_budgets(1) == []
    assert seeded.delete_user(1)
    with pytest.raises(NotFoundError):
        seeded.list_purchases(1)


def test_other_users_purchase_is_hidden(seeded):
    seeded.add_user("bob")
    purchase = seeded.add_purchase(1, 1, 5)
    with pytest.raises(NotFoundError):
        seeded.get_purchase(2, purchase.id)
    with pytest.raises(NotFoundError):
        seeded.update_purchase(2, purchase.id, 1)


def test_rename_to_taken_name_conflicts(seeded):
    seeded.add_user("bob")
    with pytest.raises(ConflictError):
        seeded.update_user(2, "Alice")


@pytest.mark.parametrize("year,month", [(0, 1), (2026, 0), (True, 1)])
def test_report_rejects_bad_period(seeded, year, month):
    with pytest.raises(ValidationError):
        seeded.sum_categories(1, year, month)
