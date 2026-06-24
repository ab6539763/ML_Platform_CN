"""密码哈希测试。"""

from platform_common.security.password import hash_password, verify_password


def test_hash_and_verify_password() -> None:
    hashed = hash_password("Test@123456")
    assert hashed != "Test@123456"
    assert verify_password("Test@123456", hashed) is True
    assert verify_password("wrong", hashed) is False


def test_different_hashes_for_same_password() -> None:
    h1 = hash_password("same")
    h2 = hash_password("same")
    assert h1 != h2  # bcrypt salt 不同
