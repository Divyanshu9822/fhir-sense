from records import RXNORM, allergy

RULE = "no-known-allergy-conflict"
NONE, NO_DRUG = "716186003", "409137002"
PEANUT, PENICILLIN = "91935009", "7980"


def test_flags_no_known_allergy_beside_an_allergy(check):
    assert check(RULE, allergy(NONE), allergy(PEANUT, "food"))


def test_flags_no_known_drug_allergy_beside_a_drug_allergy(check):
    assert check(RULE, allergy(NO_DRUG), allergy(PENICILLIN, system=RXNORM))


def test_ignores_no_known_drug_allergy_beside_a_food_allergy(check):
    assert not check(RULE, allergy(NO_DRUG), allergy(PEANUT, "food"))


def test_ignores_an_allergy_that_is_no_longer_active(check):
    assert not check(RULE, allergy(NONE), allergy(PEANUT, "food", status="resolved"))


def test_ignores_an_allergy_that_was_ruled_out(check):
    refuted = allergy(PEANUT, "food") | {"verificationStatus": {"coding": [{"code": "refuted"}]}}
    assert not check(RULE, allergy(NONE), refuted)
