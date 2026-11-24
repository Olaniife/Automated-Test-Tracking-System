from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user
from sqlalchemy import or_

from app.extensions import db
from app.forms.common import ActionForm
from app.forms.transaction_forms import HandoverForm
from app.forms.user_forms import UserForm
from app.models import Role, User
from app.services.transactions import TransactionRefused, hand_over_defects, unresolved_defects_of
from app.utils.lookups import developer_choices, int_arg, role_choices, text_arg
from app.utils.permissions import ADMINISTRATOR, DEVELOPER, permission_required
from app.utils.saving import commit_changes, has_errors

bp = Blueprint("users", __name__, url_prefix="/users")


def check_unique(form, user_id=None):
    for field, column in ((form.username, User.username), (form.email, User.email)):
        query = db.select(User.user_id).where(column == field.data.strip())
        if user_id is not None:
            query = query.where(User.user_id != user_id)
        if db.session.execute(query).first():
            field.errors.append(f"This {field.label.text.lower()} is already in use.")


def fill_user(user, form):
    user.first_name = form.first_name.data.strip()
    user.last_name = form.last_name.data.strip()
    user.username = form.username.data.strip()
    user.email = form.email.data.strip().lower()
    user.role_id = form.role_id.data
    if form.password.data:
        user.set_password(form.password.data)


@bp.route("/")
@permission_required("manage_users")
def list_users():
    search, role_id, status = text_arg("q"), int_arg("role"), text_arg("status")
    query = db.select(User).join(User.role).order_by(User.last_name, User.first_name)
    if search:
        query = query.where(
            or_(
                User.first_name.contains(search, autoescape=True),
                User.last_name.contains(search, autoescape=True),
                User.username.contains(search, autoescape=True),
                User.email.contains(search, autoescape=True),
            )
        )
    if role_id:
        query = query.where(User.role_id == role_id)
    if status in ("active", "inactive"):
        query = query.where(User.is_active.is_(status == "active"))
    users = db.session.execute(query).scalars().all()
    return render_template(
        "users/list.html",
        users=users,
        roles=role_choices(),
        filters={"q": search, "role": role_id, "status": status},
    )


@bp.route("/new", methods=["GET", "POST"])
@permission_required("manage_users")
def new_user():
    form = UserForm()
    form.role_id.choices = role_choices()
    if form.validate_on_submit():
        if not form.password.data:
            form.password.errors.append("A password is required for a new account.")
        check_unique(form)
        if not has_errors(form):
            user = User()
            fill_user(user, form)
            db.session.add(user)
            if commit_changes(f"The account for {user.username} was created."):
                return redirect(url_for("users.user_detail", user_id=user.user_id))
    return render_template(
        "shared/form.html", form=form, title="New user", cancel_url=url_for("users.list_users")
    )


@bp.route("/<int:user_id>")
@permission_required("manage_users")
def user_detail(user_id):
    user = db.get_or_404(User, user_id)
    return render_template(
        "users/detail.html",
        user=user,
        open_defects=unresolved_defects_of(user) if user.has_role(DEVELOPER) else [],
        action_form=ActionForm(),
    )


@bp.route("/<int:user_id>/edit", methods=["GET", "POST"])
@permission_required("manage_users")
def edit_user(user_id):
    user = db.get_or_404(User, user_id)
    form = UserForm(obj=user)
    form.role_id.choices = role_choices()
    if form.validate_on_submit():
        check_unique(form, user_id=user.user_id)
        administrator = db.session.execute(
            db.select(Role).filter_by(role_name=ADMINISTRATOR)
        ).scalar_one()
        if user.user_id == current_user.user_id and form.role_id.data != administrator.role_id:
            form.role_id.errors.append("You cannot remove your own Administrator role.")
        if not has_errors(form):
            fill_user(user, form)
            if commit_changes(f"The account for {user.username} was updated."):
                return redirect(url_for("users.user_detail", user_id=user.user_id))
    return render_template(
        "shared/form.html",
        form=form,
        title=f"Edit user: {user.username}",
        cancel_url=url_for("users.user_detail", user_id=user.user_id),
    )


@bp.route("/<int:user_id>/deactivate", methods=["POST"])
@permission_required("manage_users")
def deactivate_user(user_id):
    user = db.get_or_404(User, user_id)
    if ActionForm().validate_on_submit():
        if user.user_id == current_user.user_id:
            flash("You cannot deactivate your own account.", "danger")
        else:
            user.is_active = False
            commit_changes(f"The account for {user.username} was deactivated. Its history is kept.")
    return redirect(url_for("users.user_detail", user_id=user.user_id))


@bp.route("/<int:user_id>/activate", methods=["POST"])
@permission_required("manage_users")
def activate_user(user_id):
    user = db.get_or_404(User, user_id)
    if ActionForm().validate_on_submit():
        user.is_active = True
        commit_changes(f"The account for {user.username} was reactivated.")
    return redirect(url_for("users.user_detail", user_id=user.user_id))


@bp.route("/<int:user_id>/handover", methods=["GET", "POST"])
@permission_required("manage_users")
def handover(user_id):
    """Predefined transaction: move a Developer's unresolved defects to another Developer."""
    user = db.get_or_404(User, user_id)
    defects = unresolved_defects_of(user)
    if not defects:
        flash(f"{user.full_name} has no unresolved defects to hand over.", "info")
        return redirect(url_for("users.user_detail", user_id=user.user_id))

    form = HandoverForm()
    form.to_user_id.choices = [
        (choice_id, name) for choice_id, name in developer_choices() if choice_id != user.user_id
    ]
    if form.validate_on_submit():
        if form.deactivate.data and user.user_id == current_user.user_id:
            form.deactivate.errors.append("You cannot deactivate your own account.")
        if not has_errors(form):
            try:
                moved = hand_over_defects(
                    from_user=user,
                    to_user=db.session.get(User, form.to_user_id.data),
                    deactivate=form.deactivate.data,
                )
            except TransactionRefused as refusal:
                db.session.rollback()
                flash(str(refusal), "danger")
            else:
                message = f"{len(moved)} defect(s) were handed over"
                message += " and the account was deactivated." if form.deactivate.data else "."
                if commit_changes(message):
                    return redirect(url_for("users.user_detail", user_id=user.user_id))
    return render_template(
        "shared/form.html",
        form=form,
        title=f"Hand over {user.full_name}'s unresolved defects",
        subtitle=f"{len(defects)} unresolved defect(s): "
        + ", ".join(f"#{defect.defect_id}" for defect in defects),
        cancel_url=url_for("users.user_detail", user_id=user.user_id),
    )
