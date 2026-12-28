from records import body, patient

RULE = "weight-in-pounds"
TODDLER = patient("2022-06-01")


def test_flags_a_toddler_weighed_in_pounds(check):
    visits = [*body("2023-10-01", 10.4, 78), *body("2024-01-01", 11, 81)]
    assert check(RULE, TODDLER, *visits, *body("2024-04-01", 25.1, 83))


def test_flags_a_single_visit_when_the_bmi_gives_it_away(check):
    assert check(RULE, patient(), *body("2024-01-01", 154.3, 170, 24.2))


def test_ignores_pounds_with_the_right_unit(check):
    visits = [*body("2022-01-01", 72, 170), *body("2023-01-01", 73, 170)]
    pounds = body("2024-01-01", 159, 170, weight_unit="[lb_av]")
    assert not check(RULE, patient(), *visits, *pounds)


def test_ignores_a_baby_who_doubles_in_weight(check):
    baby = patient("2024-01-01")
    visits = [*body("2024-01-02", 3.4, 50), *body("2024-03-01", 5.2, 58)]
    assert not check(RULE, baby, *visits, *body("2024-06-01", 7.5, 66))


def test_flags_the_larger_of_two_weights(check):
    first, second = body("2024-05-01", 11.3), body("2024-06-01", 25)
    (match,) = check(RULE, TODDLER, *first, *second)
    assert match.records == (f"Observation/{second[0]['id']}",)


def test_ignores_two_weights_many_years_apart(check):
    visits = [*body("2010-01-01", 60, 170), *body("2024-01-01", 132, 170)]
    assert not check(RULE, patient(), *visits)


def test_does_not_blame_the_visit_beside_the_wrong_one(check):
    days = ("2020-01-01", "2021-01-01", "2022-01-01", "2023-01-01")
    weights = (70, 71, 158, 72)
    records = [r for day, weight in zip(days, weights, strict=True) for r in body(day, weight, 170)]
    assert len(check(RULE, patient(), *records)) == 1
