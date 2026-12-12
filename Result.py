from Attributes import *
from Enemy import Enemy

class Result:
    def __init__(self, charName: str, charRole: Role, atkType: list, eleType: list, broken: list[Enemy], turnDmg: float, ElationturnDMG: float, TrueDmg: float,
                 wbDmg: float, HPGain: float, Damaging: float,errGain: float, turnName: str, enemiesHit: list[Enemy], preHitStatus: list[bool]):
        self.charName = charName
        self.charRole = charRole
        self.atkType = atkType
        self.eleType = eleType
        self.brokenEnemy = broken
        self.turnDmg = turnDmg
        self.ElationturnDMG = ElationturnDMG
        self.TrueDmg = TrueDmg
        self.TotalDamage = self.turnDmg + self.ElationturnDMG + self.TrueDmg
        self.wbDmg = wbDmg
        self.HPGain = HPGain
        self.HPLoss = Damaging
        self.errGain = errGain
        self.turnName = turnName
        self.enemiesHit = enemiesHit
        self.preHitStatus = preHitStatus
        self.numKills = 0
        self.debuffsApplied: list = []  # list of Debuff objects applied this turn, set in processTurnList

    def __str__(self) -> str:
        eHit = [e.enemyID for e in self.enemiesHit]
        broken = [e.enemyID for e in self.brokenEnemy]
        return f"{self.turnName} | {self.charName} | {self.charRole.name} | TOTALDMG: {self.TotalDamage:.3f} | DMG: {self.turnDmg:.3f} | ELADMG: {self.ElationturnDMG:.3f} | TRUEMG: {self.TrueDmg:.3f} | Enemies Hit: {eHit} | Enemies Broken: {broken} | WB DMG: {self.wbDmg:.3f} | Energy: {self.errGain:.3f} | Amount HP Healed: {self.HPGain:.3f} | Amount HP Lost: {self.HPLoss:.3f}"

class Special:
    def __init__(self, name: str, enemies=None, attr1=None, attr2=None, attr3=None, attr4=None, attr5=None, attr6=None,
                 attr7=None, attr8=None, attr9=None, attr10=None, attr11=None, attr12=None, attr13=None, attr14=None,
                 attr15=None):
        self.specialName = name
        self.enemies = enemies
        self.attr1 = attr1
        self.attr2 = attr2
        self.attr3 = attr3
        self.attr4 = attr4
        self.attr5 = attr5
        self.attr6 = attr6
        self.attr7 = attr7
        self.attr8 = attr8
        self.attr9 = attr9
        self.attr10 = attr10
        self.attr11 = attr11
        self.attr12 = attr12
        self.attr13 = attr13
        self.attr14 = attr14
        self.attr15 = attr15

    def __str__(self) -> str:
        return f"{self.specialName} | Attr1: {self.attr1} | Attr2: {self.attr2} | Attr3: {self.attr3} | Attr4: {self.attr4} | Attr5: {self.attr5} | Attr6: {self.attr6} | Attr7: {self.attr7} | Attr8: {self.attr8} | Attr9: {self.attr9}"