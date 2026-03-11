import pymysql
pymysql.version_info = (2, 2, 1, "final", 0)  # Engaña a Django
pymysql.install_as_MySQLdb()