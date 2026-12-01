"""Shared debit validation; callers commit a candidate profile atomically."""

def debit(profile, amount):
    if type(amount) is not int or amount < 0:
        return False, '잘못된 금액입니다.'
    if profile['meso'] < amount:
        return False, '메소가 부족합니다.'
    profile['meso'] -= amount
    return True, ''
