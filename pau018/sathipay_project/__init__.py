"""Compatibility shim for using PyMySQL with Django on Windows."""

import pymysql

# Django's MySQL backend checks for the mysqlclient API version. PyMySQL
# provides a compatible DB-API implementation, so we expose a supported tuple.
pymysql.version_info = (2, 2, 1, "final", 0)
pymysql.install_as_MySQLdb()