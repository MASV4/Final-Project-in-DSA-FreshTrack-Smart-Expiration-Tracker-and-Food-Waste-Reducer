"""Flask-WTF forms (server-side validation for every user input)."""
from datetime import date

from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import (BooleanField, DateField, FloatField, IntegerField, PasswordField,
                     SelectField, StringField, SubmitField, TextAreaField)
from wtforms.validators import (DataRequired, Email, EqualTo, InputRequired, Length,
                                NumberRange, Optional, ValidationError)

from services.constants import CATEGORIES, DISPOSAL_REASONS, LOCATIONS, UNITS
from services.expiration_monitor import today


def _strip(v):
    return v.strip() if isinstance(v, str) else v


def _password_strength(form, field):
    pw = field.data or ""
    if not (any(c.isalpha() for c in pw) and any(c.isdigit() for c in pw)):
        raise ValidationError("Password must contain at least one letter and one number.")


class RegisterForm(FlaskForm):
    full_name = StringField("Full name", filters=[_strip],
                            validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Email address", filters=[lambda v: _strip(v).lower() if v else v],
                        validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128),
                                                     _password_strength])
    confirm_password = PasswordField("Confirm password", validators=[
        DataRequired(), EqualTo("password", message="Passwords do not match.")])
    submit = SubmitField("Create account")


class LoginForm(FlaskForm):
    email = StringField("Email address", filters=[lambda v: _strip(v).lower() if v else v],
                        validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Keep me signed in")
    submit = SubmitField("Log in")


class ForgotPasswordForm(FlaskForm):
    email = StringField("Email address", filters=[lambda v: _strip(v).lower() if v else v],
                        validators=[DataRequired(), Email()])
    submit = SubmitField("Send reset link")


class ResetPasswordForm(FlaskForm):
    password = PasswordField("New password", validators=[DataRequired(), Length(min=8, max=128),
                                                         _password_strength])
    confirm_password = PasswordField("Confirm new password", validators=[
        DataRequired(), EqualTo("password", message="Passwords do not match.")])
    submit = SubmitField("Reset password")


class FoodForm(FlaskForm):
    food_name = StringField("Food name", filters=[_strip],
                            validators=[DataRequired(message="Food name is required."),
                                        Length(max=100)])
    category = SelectField("Food category", choices=CATEGORIES)
    quantity = FloatField("Quantity", validators=[
        InputRequired(message="Quantity is required."),
        NumberRange(min=0.001, max=100000, message="Quantity must be greater than zero.")],
        render_kw={"step": "any", "min": "0.001"})
    unit = SelectField("Unit of measurement", choices=UNITS)
    purchase_date = DateField("Purchase date", default=today, validators=[
        DataRequired(message="Enter a valid purchase date.")])
    expiration_date = DateField("Expiration date", validators=[
        DataRequired(message="Enter a valid expiration date.")])
    storage_location = SelectField("Storage location", choices=LOCATIONS)
    estimated_price = FloatField("Estimated price (total paid)", default=0.0, validators=[
        Optional(), NumberRange(min=0, max=10_000_000, message="Price cannot be negative.")],
        render_kw={"step": "0.01", "min": "0"})
    image = FileField("Food image (optional)", validators=[
        FileAllowed(["png", "jpg", "jpeg", "gif", "webp"], "Images only (png, jpg, gif, webp).")])
    remove_image = BooleanField("Remove current image")
    allow_expired = BooleanField("This item was already expired when I bought it")
    notes = TextAreaField("Additional notes", filters=[_strip], validators=[Length(max=500)])
    submit = SubmitField("Save food item")

    def validate_purchase_date(self, field):
        if field.data and field.data > today():
            raise ValidationError("Purchase date cannot be in the future.")
        if field.data and field.data.year < 2000:
            raise ValidationError("Purchase date is too far in the past.")

    def validate_expiration_date(self, field):
        if field.data and not (2000 <= field.data.year <= 2100):
            raise ValidationError("Expiration date must be between the years 2000 and 2100.")

    def validate(self, extra_validators=None):
        ok = super().validate(extra_validators)
        if ok and self.expiration_date.data < self.purchase_date.data and not self.allow_expired.data:
            self.expiration_date.errors.append(
                "Expiration date is earlier than the purchase date. Tick the box below if you "
                "really bought food that was already expired.")
            return False
        return ok


class PartialConsumeForm(FlaskForm):
    quantity = FloatField("Quantity consumed", validators=[
        InputRequired(message="Enter the quantity consumed."),
        NumberRange(min=0.001, message="Quantity must be greater than zero.")],
        render_kw={"step": "any", "min": "0.001"})
    submit = SubmitField("Record consumption")


class DiscardForm(FlaskForm):
    quantity = FloatField("Quantity discarded", validators=[
        InputRequired(message="Enter the quantity discarded."),
        NumberRange(min=0.001, message="Quantity must be greater than zero.")],
        render_kw={"step": "any", "min": "0.001"})
    reason = SelectField("Disposal reason", choices=DISPOSAL_REASONS)
    submit = SubmitField("Record discard")


class ProfileForm(FlaskForm):
    full_name = StringField("Full name", filters=[_strip],
                            validators=[DataRequired(), Length(min=2, max=120)])
    submit = SubmitField("Save profile")


class PasswordForm(FlaskForm):
    current_password = PasswordField("Current password", validators=[DataRequired()])
    new_password = PasswordField("New password", validators=[
        DataRequired(), Length(min=8, max=128), _password_strength])
    confirm_password = PasswordField("Confirm new password", validators=[
        DataRequired(), EqualTo("new_password", message="Passwords do not match.")])
    submit = SubmitField("Change password")


class PreferencesForm(FlaskForm):
    notifications_enabled = BooleanField("Generate expiration notifications")
    alert_days = IntegerField("Warn me when food expires within (days)", validators=[
        InputRequired(), NumberRange(min=1, max=7, message="Choose between 1 and 7 days.")],
        render_kw={"min": "1", "max": "7"})
    submit = SubmitField("Save preferences")
