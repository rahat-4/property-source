class bigint(int):
    def __new__(cls, value=0):
        if not (-9223372036854775808 <= value <= 9223372036854775807):
            raise ValueError("Value is out of range for bigint.")
        return super(bigint, cls).__new__(cls, value)


class smallint(int):
    def __new__(cls, value=0):
        if not (-2147483647 <= value <= 2147483648):
            raise ValueError("Value is out of range for smallint.")
        return super(smallint, cls).__new__(cls, value)


class decimal(float):
    def __new__(cls, value=0.0, max_digits_before=131072, max_digits_after=15):
        # Convert the value to a string to analyze the number of digits before and after the decimal point
        value_str = str(value)

        # Split the string into parts before and after the decimal point
        if "." in value_str:
            before_decimal, after_decimal = value_str.split(".")
        else:
            before_decimal = value_str
            after_decimal = ""

        # Check the number of digits before and after the decimal point
        if (
            len(before_decimal) > max_digits_before
            or len(after_decimal) > max_digits_after
        ):
            raise ValueError("Invalid number of digits for decimal.")

        return super(decimal, cls).__new__(cls, value)


class money(float):
    def __new__(cls, value=0.0, max_digits_before=131072, max_digits_after=34):
        # Convert the value to a string to analyze the number of digits before and after the decimal point
        value_str = str(value)

        # Split the string into parts before and after the decimal point
        if "." in value_str:
            before_decimal, after_decimal = value_str.split(".")
        else:
            before_decimal = value_str
            after_decimal = ""

        # Check the number of digits before and after the decimal point
        if (
            len(before_decimal) > max_digits_before
            or len(after_decimal) > max_digits_after
        ):
            raise ValueError("Invalid number of digits for money.")

        return super(money, cls).__new__(cls, value)
