from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, TextAreaField, DecimalField, IntegerField, SelectField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Regexp, NumberRange


class RegisterForm(FlaskForm):
    first_name = StringField("First Name", validators=[DataRequired(), Length(max=100)])
    last_name = StringField("Last Name", validators=[DataRequired(), Length(max=100)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=255)])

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

    delivery_instructions = TextAreaField("Delivery Instructions (optional)")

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
