import logging

from Lightcones.Remembrance.RiseAndSing import RiseAndSing
from Lightcones.Remembrance.MemorysCurtainNeverFalls import MemorysCurtainNeverFalls
from Relics.WorldRemakingDeliverer import WorldRemakingDeliverer
from Planars.AmphoreusTheEternalLand import AmphoreusTheEternalLand
from Planars.SprightlyVonwacq import SprightlyVonwacq
from Buff import *
from Character import Character
from Delay_Text import *
from RelicStats import RelicStats
from Result import *
from Turn_Text import Turn
from Healing import *

logger = logging.getLogger(__name__)

OFF_BAR_SPD = 0.0001      # SPD of a unit that has no place on the action bar (same convention as Memosprite.OFF_FIELD_SPD)


class RobinSummeretto(Character):
    """
    She owns the Vibes and the Fever state; the Summer Songbirds (SummerSongbirds.py) are her memosprite and talk to her only through
    `vibes`, `feverActive`, `eidolon`, `onFeverStart()` / `onFeverEnd()` and the Turn named "SongbirdsSpawn".
    Put her BEFORE the Songbirds in the team list and give the Songbirds to startSimulator through `extraChars`.
    """
    # Standard Character Properties
    name = "RobinSummeretto"
    path = Path.REMEMBRANCE
    element = Element.WIND
    scaling = Scaling.HP
    baseHP = 1203
    baseATK = 602
    baseDEF = 485
    baseSPD = 95
    maxEnergy = 140
    ultCost = 140
    currEnergy = 70
    currAV = 0
    aggro = 100
    buffList = []

    # Unique Character Properties
    hasMemosprite = True
    GrooveOnHeal = True
    CountMemoAttacks = True  # attacks of other memosprites (Mem) give Vibes too
    VIBES_PER_ABILITY = True  # every distinct attack of an ally gives a Vibe (False: one Vibe per ally and action, the old behaviour)
    SONGBIRDS_GIVE_VIBES = True  # her own Songbirds' attack (Chirrup Quartet) gives a Vibe like any ally attack (spreadsheet: +1 per Songbirds turn; the kit text only says "an ally uses an attack"). False = she does not count them
    ULT_MIN_AV_FRACTION = 0.25  # she only ults while the ult target's next turn is further away than this share of its full action value; 0 = always ult

    ATTACK_TYPES = (AtkType.BSC, AtkType.SKL, AtkType.ULT, AtkType.FUA, AtkType.MEMO, AtkType.ELAPUNCH, AtkType.ELABANGER)

    def __init__(self, pos: int, role: Role, defaultTarget: int = -1, lc = None, r1 = None, r2 = None, pl = None, subs = None, eidolon = 6, targetPrio = Priority.BROKEN, rotation = None, ultTarget: Role = Role.DPS) -> None:
        super().__init__(pos, role, defaultTarget, eidolon, targetPrio)
        self.lightcone = lc if lc else MemorysCurtainNeverFalls(self.role, 5)
        self.relic1 = r1 if r1 else WorldRemakingDeliverer(self.role, 4)
        self.relic2 = None if self.relic1.setType == 4 else (r2 if r2 else None)
        self.planar = pl if pl else SprightlyVonwacq(self.role)
        # sub rolls: SPD, HP, ATK, DEF, HP%, ATK%, DEF%, BE%, EHR%, RES%, CR%, CD% | main stats: Body, Boots, Sphere, Rope
        self.relicStats = subs if subs else RelicStats(8, 2, 2, 2, 9, 2, 2, 2, 2, 2, 2, 9, StatTypes.HP_PERCENT, StatTypes.SPD,
                                                       StatTypes.HP_PERCENT, StatTypes.ERR_PERCENT)
        self.rotation = rotation if rotation else ["E"]
        self.ultTarget = ultTarget
        # per-instance state (class-level lists/flags would be shared between runs)
        self.vibes = 0
        self.groove = 0
        self.feverActive = False
        self.technique = True
        self.guestRole = None            # ally that currently is the Special Guest
        self.maxHPNow = 0.0              # snapshots refreshed at the start of every unit's turn (handleSpec)
        self.atkNow = 0.0
        self.allyATK = {}
        self._vibeActionId = -1          # Character.actionId of the unit turn / Ultimate the bookkeeping below belongs to
        self._abilityKeys = set()        # attacks that already gave a Vibe in this action (an ability with several Turns gives one Vibe)
        self._supportGiven = False       # healing / Shields only give a Vibe the first time in a turn
        self._firstGainDone = False      # E2 and Groove only act on the first Vibe gain of a turn
        self._shieldSeq = getattr(Character, "shieldEventSeq", 0)   # Shield events (handleAdditions in MainFunctions) that were seen already
        self._deviatedKind = {}

    # ------------------------------------------------------------------ helpers
    @property
    def vibeCap(self) -> int:
        return 70 if self.eidolon >= 2 else 50

    def getSongbirds(self):
        return next((c for c in (Character._current_player_team or []) if c.name == "SummerSongbirds"), None)

    def addVibes(self, amount: int, reason: str = "") -> int:
        before = self.vibes
        self.vibes = min(self.vibeCap, self.vibes + amount)
        logger.info(f"{self.name}: Vibes {before} -> {self.vibes}" + (f" | {reason}" if reason else ""))
        return self.vibes - before

    # ------------------------------------------------------------------ Ultimate timing
    def _pickUltTarget(self):
        """The ally her Ultimate goes to: `ultTarget` (the DPS by default), otherwise the first real character."""
        team = Character._current_player_team or []
        ally = next((c for c in team if c.role == self.ultTarget and c is not self), None)
        if ally is None:
            ally = next((c for c in team if c is not self and not getattr(c, "isMemosprite", False) and not c.isSummon()), None)
        return ally

    def canUseUlt(self) -> bool:
        """The Ultimate advances the target by 100%: it is only worth it while the target's next turn is still further away than
        ULT_MIN_AV_FRACTION of its full action value (10000 / SPD), otherwise most of the advance is wasted and she waits."""
        if not super().canUseUlt():
            return False
        if self.ULT_MIN_AV_FRACTION <= 0:
            return True
        ally = self._pickUltTarget()
        if ally is None or not getattr(ally, "currSPD", 0) > 0:
            return True
        return ally.currAV > self.ULT_MIN_AV_FRACTION * (10000 / ally.currSPD)

    def spdOverride(self):
        # In Fever Robin takes no turns: she has no place on the action bar until the Songbirds leave
        return OFF_BAR_SPD if self.feverActive else None

    def _energyTurn(self, amount: float, name: str) -> Turn:
        return Turn(self.name, self.role, -1, Targeting.NA, [AtkType.SPECIAL], [self.element], [0, 0], [0, 0], amount,
                    self.scaling, 0, name)

    def equip(self):  # function to add base buffs to wearer
        bl, dbl, al, dl, hl, sl = super().equip()
        bl.append(Buff("RobinSummerettoTraceCR", StatTypes.CR_PERCENT, 0.067, self.role))
        bl.append(Buff("RobinSummerettoTraceSPD", StatTypes.SPD, 14, self.role))
        bl.append(Buff("RobinSummerettoTraceHP", StatTypes.HP_PERCENT, 0.18, self.role))
        bl.append(Buff("RobinRebuiltHarmonyCR", StatTypes.CR_PERCENT, 0.50, self.role))          # A6: +50% CRIT Rate (the Songbirds get their own)
        if self.eidolon >= 2:
            bl.append(Buff("RobinE2ResPen", StatTypes.PEN, 0.18, Role.ALL, [AtkType.ALL], 1, 1, self.role, TickDown.PERM))
        return bl, dbl, al, dl, hl, sl

    # ------------------------------------------------------------------ actions
    def useBsc(self, enemyID=-1):
        bl, dbl, al, dl, tl, hl, sl = super().useBsc(enemyID)
        e5Mul = 1.1 if self.eidolon >= 5 else 1.0
        tl.append(Turn(self.name, self.role, self.bestEnemy(enemyID), Targeting.SINGLE, [AtkType.BSC], [self.element], [e5Mul, 0],
                       [10, 0], 20, self.scaling, 1, "RobinSummerettoBasic"))
        return bl, dbl, al, dl, tl, hl, sl

    def useSkl(self, enemyID=-1):
        # Summons Bessie; with the Songbirds already out it heals them (resolved in SummerSongbirds.allyTurn) and gives 6 Vibes
        bl, dbl, al, dl, tl, hl, sl = super().useSkl(enemyID)
        birds = self.getSongbirds()
        if birds is not None and birds.MemoActive:
            self.addVibes(6, "Skill (Songbirds already out)")
        tl.append(Turn(self.name, self.role, self.bestEnemy(enemyID=-1), Targeting.NA, [AtkType.SKL], [self.element], [0, 0], [0, 0],
                       30, self.scaling, -1, "SongbirdsSpawn"))
        return bl, dbl, al, dl, tl, hl, sl

    def useUlt(self, enemyID=-1):
        self.currEnergy = self.currEnergy - self.ultCost
        bl, dbl, al, dl, tl, hl, sl = super().useUlt(enemyID)
        e5Mul = 0.216 if self.eidolon >= 5 else 0.20
        ally = self._pickUltTarget()
        if ally is not None:
            role = ally.role
            refill = e5Mul * ally.maxEnergy
            al.append(Advance("RobinSummerettoUltADV", role, 1.00))
            if refill > 0:
                bl.append(Buff("RobinSummerettoUltEnergy", StatTypes.ERR_F, refill, role, [AtkType.ALL], 1, 1, role, TickDown.START))
            # Special Guest (marker buff: Robin reads it back through handleSpec): 2 turns, ticks on the guest's own turns
            bl.append(Buff("RobinSpecialGuest", StatTypes.DMG_PERCENT, 0, role, [AtkType.ALL], 2, 1, role, TickDown.END))
            self.guestRole = role
        tl.append(Turn(self.name, self.role, self.bestEnemy(enemyID=-1), Targeting.NA, [AtkType.ULT], [self.element], [0, 0], [0, 0],
                       5, self.scaling, 0, "RobinSummerettoUlt"))
        return bl, dbl, al, dl, tl, hl, sl

    # ------------------------------------------------------------------ Vibes
    # Talent: +1 Vibe whenever an ally uses an attack, or provides healing / a Shield for the first time in a turn.
    # Special Guest: that ally's attacks (and healing / Shields) give 2 extra, i.e. 3 in total.
    def _countsAsAlly(self, role) -> bool:
        ally = next((c for c in (Character._current_player_team or []) if c.role == role), None)
        if ally is None or ally is self:
            return False
        if ally.name == "SummerSongbirds":
            return self.SONGBIRDS_GIVE_VIBES
        if getattr(ally, "isMemosprite", False) and not self.CountMemoAttacks:
            return False
        return True

    def _isAttack(self, result: Result) -> bool:
        # damage > 0: support abilities are processed as a Turn aimed at an enemy too (enemiesHit is filled, nothing is dealt) and are no attack
        dealt = (getattr(result, "TotalDamage", 0) or 0) > 0
        return dealt and any(a in self.ATTACK_TYPES for a in (result.atkType or []))

    def _vibeEvents(self, turn: Turn, result: Result) -> list:
        """What in this Turn gives Vibes: [(ally role, "attack" | "heal", key)]."""
        events = []
        role = result.charRole
        if self._countsAsAlly(role) and self._isAttack(result):
            key = (role, frozenset(a.name for a in (result.atkType or []))) if self.VIBES_PER_ABILITY else (role,)
            events.append((role, "attack", key))
        if (getattr(result, "HPGain", 0) or 0) > 0:
            # the Healing entries wait until the next Turn is processed, so the healer is taken from them (MainFunctions: Result.healerRoles)
            healers = getattr(result, "healerRoles", None)
            if healers is None:
                healers = [role]
            healers = [h for h in healers if self._countsAsAlly(h)]
            if healers:
                healer = next((h for h in healers if h == self.guestRole), healers[0])
                events.append((healer, "heal", None))
        return events

    def _newAction(self):
        if Character.actionId != self._vibeActionId:
            self._vibeActionId = Character.actionId
            self._abilityKeys = set()
            self._supportGiven = False
            self._firstGainDone = False

    def _pollShields(self, bl: list):
        """A Shield provided by an ally (event written by handleAdditions in MainFunctions) counts like healing."""
        ev = getattr(Character, "shieldEvent", None)
        if ev is None or ev[0] <= self._shieldSeq:
            return
        self._shieldSeq = ev[0]
        if ev[1] == 0:                       # before the battle (techniques)
            return
        givers = [r for r in ev[2] if self._countsAsAlly(r)]
        if not givers:
            return
        self._newAction()
        self._supportVibes(next((g for g in givers if g == self.guestRole), givers[0]), "shield", bl)

    def _gainVibes(self, role, label: str, bl: list):
        gain = 3 if role == self.guestRole else 1
        if self.eidolon >= 2 and not self._firstGainDone:
            gain += 2
        self.addVibes(gain, label)
        if not self._firstGainDone:
            self._firstGainDone = True
            if self.groove > 0:
                self.groove -= 1
                bl.append(Buff("RobinSummerettoGrooveEnergy", StatTypes.ERR_F, 3, self.role))
        self._deviatedChords(role, bl)

    def _supportVibes(self, role, kind: str, bl: list):
        if self.GrooveOnHeal:
            self.groove = 12
        if self._supportGiven:
            return
        self._supportGiven = True
        self._gainVibes(role, f"ally {kind} ({role.name})", bl)

    def _deviatedChords(self, role: Role, bl: list):
        v = self.vibes
        allyATK = self.allyATK.get(role)
        useATK = allyATK is not None and allyATK > self.atkNow
        kind = "ATK" if useATK else "CD"
        if useATK:
            hp = self.maxHPNow if self.maxHPNow > 0 else self.maxHP
            bl.append(Buff("RobinDeviatedATK", StatTypes.ATK, (0.16 + 0.004 * v) * hp, role,
                           [AtkType.ALL], 2, 1, role, TickDown.END))
        else:
            bl.append(Buff("RobinDeviatedCD", StatTypes.CD_PERCENT, 0.40 + 0.015 * v, role,
                           [AtkType.ALL], 2, 1, role, TickDown.END))
        other = self._deviatedKind.get(role)
        if other is not None and other != kind:     # the other variant (from an earlier action) ends
            bl.append(Buff("RobinDeviatedATK" if kind == "CD" else "RobinDeviatedCD",
                           StatTypes.ATK if kind == "CD" else StatTypes.CD_PERCENT, 0.0, role, [AtkType.ALL], 2, 1, role, TickDown.END))
        self._deviatedKind[role] = kind

    def allyTurn(self, turn: Turn, result: Result):
        bl, dbl, al, dl, tl, hl, sl = super().allyTurn(turn, result)
        self._newAction()
        self._pollShields(bl)
        for role, kind, key in self._vibeEvents(turn, result):
            if kind == "attack":
                if key in self._abilityKeys:
                    continue
                self._abilityKeys.add(key)
                self._gainVibes(role, f"ally attack ({turn.moveName})", bl)
            else:
                self._supportVibes(role, kind, bl)
        v = self.vibes
        e3Mul = 0.16 if self.eidolon >= 3 else 0.15
        zone = e3Mul + 0.005 * v
        feverDMG = (0.66 + 0.022 * v) if self.eidolon >= 3 else (0.60 + 0.02 * v)
        bl.append(Buff("RobinZoneShred", StatTypes.SHRED, zone, Role.ALL, [AtkType.ALL], 1, 1, self.role, TickDown.PERM))
        bl.append(Buff("RobinFeverDMG", StatTypes.DMG_PERCENT, feverDMG, self.role, [AtkType.ALL], 1, 1, self.role, TickDown.PERM))
        return bl, dbl, al, dl, tl, hl, sl

    def ownTurn(self, turn: Turn, result: Result):
        bl, dbl, al, dl, tl, hl, sl = super().ownTurn(turn, result)
        v = self.vibes
        e3Mul = 0.16 if self.eidolon >= 3 else 0.15
        zone = e3Mul + 0.005 * v
        feverDMG = (0.66 + 0.022 * v) if self.eidolon >= 3 else (0.60 + 0.02 * v)
        bl.append(Buff("RobinZoneShred", StatTypes.SHRED, zone, Role.ALL, [AtkType.ALL], 1, 1, self.role, TickDown.PERM))
        bl.append(Buff("RobinFeverDMG", StatTypes.DMG_PERCENT, feverDMG, self.role, [AtkType.ALL], 1, 1, self.role, TickDown.PERM))
        return bl, dbl, al, dl, tl, hl, sl

    # ------------------------------------------------------------------ Fever (called by the Songbirds)
    def onFeverStart(self):
        bl, dbl, al, dl, tl = [], [], [], [], []
        self.feverActive = True
        if self.eidolon >= 4:
            self.addVibes(12, "E4 (entering Fever)")
        v = self.vibes
        e3Mul = 0.16 if self.eidolon >= 3 else 0.15
        zone = e3Mul + 0.005 * v
        feverDMG = (0.66 + 0.022 * v) if self.eidolon >= 3 else (0.60 + 0.02 * v)
        bl.append(Buff("RobinZoneShred", StatTypes.SHRED, zone, Role.ALL, [AtkType.ALL], 1, 1, self.role, TickDown.PERM))
        bl.append(Buff("RobinFeverDMG", StatTypes.DMG_PERCENT, feverDMG, self.role, [AtkType.ALL], 1, 1, self.role, TickDown.PERM))
        birds = self.getSongbirds()
        if birds is not None:
            bl.append(Buff("RobinFeverDMG", StatTypes.DMG_PERCENT, feverDMG, birds.role, [AtkType.ALL], 1, 1, birds.role, TickDown.PERM))
        if self.eidolon >= 6:
            self.maxEnergy = 280
            bl.append(Buff("RobinE6FeverEnergy", StatTypes.ERR_F, 140, self.role, [AtkType.ALL], 1, 1, self.role, TickDown.END))
        logger.info(f"{self.name}: Fever starts (Vibes {v}, Zone {zone:.3f}, DMG +{feverDMG:.3f})")
        return bl, dbl, al, dl, tl

    def onFeverEnd(self):
        bl, dbl, al, dl, tl = [], [], [], [], []
        self.feverActive = False
        bl.append(Buff("RobinZoneShred", StatTypes.SHRED, 0.0, Role.ALL, [AtkType.ALL], 1, 1, self.role, TickDown.PERM))
        bl.append(Buff("RobinFeverDMG", StatTypes.DMG_PERCENT, 0.0, self.role, [AtkType.ALL], 1, 1, self.role, TickDown.PERM))
        birds = self.getSongbirds()
        if birds is not None:
            bl.append(Buff("RobinFeverDMG", StatTypes.DMG_PERCENT, 0.0, birds.role, [AtkType.ALL], 1, 1, birds.role, TickDown.PERM))
        if self.maxEnergy != type(self).maxEnergy:
            self.maxEnergy = type(self).maxEnergy
            self.currEnergy = min(self.currEnergy, self.maxEnergy)
        logger.info(f"{self.name}: Fever ends")
        return bl, dbl, al, dl, tl

    # ------------------------------------------------------------------ turn flow
    def takeTurn(self) -> str:
        res = super().takeTurn()
        birds = self.getSongbirds()
        if birds is not None and not birds.MemoActive:
            return "E"           # no Songbirds out: summon Bessie
        return res

    def handleSpecialStart(self, specialRes: Special):
        bl, dbl, al, dl, tl, hl, sl = super().handleSpecialStart(specialRes)   # also stores enemyStatus for bestEnemy()
        # snapshots from the engine (handleSpec): Special Guest, Robin's Max HP / ATK, the allies' ATK (for Deviated Chords)
        self.guestRole = specialRes.attr1
        self._newAction()
        self.maxHPNow = specialRes.attr2 or 0.0
        self.atkNow = specialRes.attr3 or 0.0
        self.allyATK = specialRes.attr4 or {}
        if self.technique:
            self.technique = False
            self.addVibes(6, "Technique")
            bl.append(Buff("RobinTechniqueDMG", StatTypes.DMG_PERCENT, 0.30, Role.ALL, [AtkType.ALL], 2, 1,
                           Role.SELF, TickDown.END))
            al.append(Advance("RobinSummerettoTechADV", self.role, 0.20))
        self._pollShields(bl)
        v = self.vibes
        e3Mul = 0.16 if self.eidolon >= 3 else 0.15
        zone = e3Mul + 0.005 * v
        feverDMG = (0.66 + 0.022 * v) if self.eidolon >= 3 else (0.60 + 0.02 * v)
        bl.append(Buff("RobinZoneShred", StatTypes.SHRED, zone, Role.ALL, [AtkType.ALL], 1, 1, self.role, TickDown.PERM))
        bl.append(Buff("RobinFeverDMG", StatTypes.DMG_PERCENT, feverDMG, self.role, [AtkType.ALL], 1, 1, self.role, TickDown.PERM))
        return bl, dbl, al, dl, tl, hl, sl

    def handleSpecialEnd(self, specialRes: Special):
        bl, dbl, al, dl, tl, hl, sl = super().handleSpecialEnd(specialRes)
        self._newAction()
        self._pollShields(bl)
        return bl, dbl, al, dl, tl, hl, sl