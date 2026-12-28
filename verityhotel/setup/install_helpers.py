import frappe

from verityhotel.setup.custom_fields import ensure_custom_fields
from verityhotel.setup.roles import ensure_roles
from verityhotel.setup.workspace import ensure_workspace


def run_post_install_setup():
	ensure_roles()
	ensure_custom_fields()
	ensure_workspace()


def run_post_migrate_setup():
	ensure_roles()
	ensure_custom_fields()
	ensure_workspace()
