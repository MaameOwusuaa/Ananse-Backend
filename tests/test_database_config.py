import unittest

from app.core.database import _prepare_url


class DatabaseConfigTests(unittest.TestCase):
    def test_mysql_boolean_options_are_passed_as_booleans(self):
        url, connect_args = _prepare_url(
            "mysql+mysqlconnector://user:password@localhost/ananse"
            "?ssl_verify_cert=false&ssl_verify_identity=1&ssl-mode=REQUIRED"
            "&charset=utf8mb4"
        )

        self.assertIs(connect_args["ssl_verify_cert"], False)
        self.assertIs(connect_args["ssl_verify_identity"], True)
        self.assertEqual(dict(url.query), {"charset": "utf8mb4"})

    def test_invalid_boolean_option_fails_with_option_name(self):
        with self.assertRaisesRegex(ValueError, "ssl_verify_cert"):
            _prepare_url(
                "mysql+mysqlconnector://user:password@localhost/ananse"
                "?ssl_verify_cert=enabled"
            )


if __name__ == "__main__":
    unittest.main()
