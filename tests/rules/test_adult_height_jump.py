from records import body, patient

RULE = "adult-height-jump"
USUAL = [*body("2021-01-01", 70, 168), *body("2022-01-01", 71, 168)]


def test_flags_an_adult_who_shrinks(check):
    assert check(RULE, patient(), *USUAL, *body("2023-01-01", 70, 138))


def test_ignores_small_differences(check):
    assert not check(RULE, patient(), *USUAL, *body("2023-01-01", 70, 160))


def test_ignores_a_growing_teenager(check):
    teen = patient("2010-01-01")
    visits = [*body("2022-06-01", 45, 150), *body("2023-05-01", 52, 163)]
    assert not check(RULE, teen, *visits, *body("2024-04-01", 60, 175))


def test_blames_the_wrong_visit_and_not_its_neighbours(check):
    wrong = body("2023-01-01", 70, 138)
    later = [*body("2023-02-01", 70, 168), *body("2024-01-01", 70, 168)]
    (match,) = check(RULE, patient(), *USUAL, *wrong, *later)
    assert match.details["height"] == "138 cm"


def test_ignores_two_heights_that_disagree(check):
    visits = [*body("2021-01-01", 70, 168), *body("2022-01-01", 70, 138)]
    assert not check(RULE, patient(), *visits)
