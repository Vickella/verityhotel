import frappe


def after_install():
	from verityhotel.setup.install_helpers import run_post_install_setup

	run_post_install_setup()


def after_migrate():
	from verityhotel.setup.install_helpers import run_post_migrate_setup

	run_post_migrate_setup()
