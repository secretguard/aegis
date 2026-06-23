from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, TextAreaField, DecimalField, IntegerField, SelectField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Regexp, NumberRange


class RegisterForm(FlaskForm):
    first_name = StringField("First Name", validators=[DataRequired(), Length(max=100)])
    last_name = StringField("Last Name", validators=[DataRequired(), Length(max=100)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=255)])

    # --------------------------------------------------------------------
    # INTENTIONALLY VULNERABLE (CWE-521: Weak Password Requirements)
    # ----------------------------------------------------------------
    # No minimum length, no complexity rule, no check against common
    # passwords. A 1-character password like "a" is currently accepted.
    # This is deliberate for an early course lab on weak password policy.
    # A later lab should add Length(min=8) plus a complexity validator.
    # ----------------------------------------------------------------
    password = PasswordField("Password", validators=[DataRequired()])
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )

    submit = SubmitField("Create Account")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    remember_me = BooleanField("Remember Me")
    submit = SubmitField("Login")


class ForgotPasswordForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    submit = SubmitField("Send Reset Link")


class ResetPasswordForm(FlaskForm):
    # Same intentional weakness as RegisterForm.password -- see note above.
    password = PasswordField("New Password", validators=[DataRequired()])
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )
    submit = SubmitField("Update Password")


class CheckoutForm(FlaskForm):
    shipping_name = StringField("Full Name", validators=[DataRequired(), Length(max=200)])
    shipping_address = StringField("Address", validators=[DataRequired(), Length(max=255)])
    shipping_city = StringField("City", validators=[DataRequired(), Length(max=100)])
    shipping_postal_code = StringField(
        "Postal Code", validators=[DataRequired(), Length(max=20)]
    )

    # ------------------------------------------------------------------
    # INTENTIONALLY VULNERABLE (CWE-79: Stored Cross-Site Scripting)
    # ------------------------------------------------------------------
    # No HTML sanitization on this field -- a DataRequired() validator
    # only checks that it is non-empty, and Optional() means it is
    # skipped entirely if left blank. Whatever the user types here is
    # stored verbatim in the database and later rendered unescaped.
    # See Order.delivery_instructions and orders/detail.html for the
    # render-side vulnerability.
    # ------------------------------------------------------------------
    delivery_instructions = TextAreaField("Delivery Instructions (optional)")

    # --------------------------------------------------------------------
    # NOTE FOR INSTRUCTORS (CWE-312 discussion point):
    # This field is validated here but is NEVER stored anywhere -- not in
    # the database, not in the session. See the checkout() view, where
    # form.card_number.data is read once for validation and then
    # discarded. A common real-world mistake is persisting raw card data
    # directly (e.g. a `card_number` database column) with no encryption
    # or tokenization, in violation of PCI-DSS. Use this field as a
    # discussion point: what would a compliant flow look like instead?
    # (Tokenization via a real payment processor; the application itself
    # should never see or store the raw card number.)
    # --------------------------------------------------------------------
    card_number = StringField(
        "Card Number (test data only, not stored)",
        validators=[
            DataRequired(),
            Regexp(r"^\d{16}$", message="Card number must be exactly 16 digits."),
        ],
    )

    submit = SubmitField("Place Order")


class ProductForm(FlaskForm):
    name = StringField("Product Name", validators=[DataRequired(), Length(max=200)])
    description = TextAreaField("Description")
    price = DecimalField(
        "Price (Rs.)", places=2, validators=[DataRequired(), NumberRange(min=0)]
    )
    stock = IntegerField(
        "Stock Quantity", validators=[DataRequired(), NumberRange(min=0)]
    )
    category_id = SelectField("Category", coerce=int, validators=[DataRequired()])
    is_active = BooleanField("Active (visible to customers)", default=True)
    submit = SubmitField("Save Product")