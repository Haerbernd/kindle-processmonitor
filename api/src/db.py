#!/usr/bin/env python3

import sfdb

class DB:
    def __init__(self, db_file: str) -> None:
        self.db: sfdb.Database = sfdb.Database(filename=db_file)

    def input(self, where: str, what: any) -> None:
        self.db[where] = what

    def read(self, where: str) -> any:
        return self.db[where]

if __name__ == '__main__':
    # GANZ DOLLE DIRTY
    db: DB = DB("./dumm.db")
    db.input("data", "Lorem Impsum Dolor Sit Amet")
