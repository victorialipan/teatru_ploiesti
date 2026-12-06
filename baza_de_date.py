"""
Conexiunea la baza de date MySQL, folosită atât de crawler, cât și de site.
"""

import pymysql
import pymysql.cursors

import config


def conectare():
    """Deschide o conexiune nouă la baza de date.
    """
    return pymysql.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        user=config.DB_UTILIZATOR,
        password=config.DB_PAROLA,
        database=config.DB_NUME,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor, # DictCursor face ca fiecare rând citit să fie un 
        #dicționar (rand["title"]) în loc de un tuplu (rand[1]), deci codul e mai ușor de citit.
    )
