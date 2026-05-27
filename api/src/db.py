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
    db: DB = DB("./ganz.toll.db")
    db.input("a", "b")
    db.input("b", 42)
    print(db.read("a"))
    print(db.read("b"))
