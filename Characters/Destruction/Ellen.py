import logging

from Buff import *
from Character import Character
from Delay_Text import *
from Delay_Text import Advance
from Healing import Healing
from Lightcones.Destruction.NoShiftsOnRainyDays import NoShiftsOnRainyDays
from Lightcones.Destruction.OnTheFallOfAnAeon import OnTheFallOfAnAeon
from Lightcones.Destruction.BrighterThanTheSun import BrighterThanTheSun
from Lightcones.Destruction.IAmAsYouBehold import IAmAsYouBehold
from Planars.TheWondrousBananAmusementPark import TheWondrousBananAmusementPark
from Planars.RutilantArena import RutilantArena
from RelicStats import RelicStats
from Relics.TheEdaciousHeretic import TheEdaciousHeretic
from Relics.HunterOfGlacialForest import HunterOfGlacialForest
from Relics.MusketeerOfWildWheat import MusketeerOfWildWheat
from Result import *
from Result import Special
from Turn_Text import Turn

logger = logging.getLogger(__name__)


class Ellen(Character):
    # Standard Character Settings
    name = "Ellen"
    path = Path.DESTRUCTION
    element = Element.ICE
    scaling = Scaling.ATK
    baseHP = 1203
    baseATK = 757
    baseDEF = 534
    baseSPD = 96
    maxEnergy = 240
    currEnergy = 120
    ultCost = 240
    currAV = 0
    aggro = 125
    dmgDct = {AtkType.BSC: 0, AtkType.FUA: 0, AtkType.SKL: 0, AtkType.ULT: 0, AtkType.BRK: 0, AtkType.SBK: 0}  # Adjust accordingly

    # Unique Character Properties
    hasSummon = True
    SharksGottaBite = 0
    BiteMarkTarget = 0
    Trace1_allies = None
    Valid_types = (AtkType.BSC, AtkType.EBSC, AtkType.UEBSC, AtkType.SKL, AtkType.ESKILL, AtkType.ULT)
    Tech = True
    RevelryInstant = 0
    ZonedInMoves = ("AstraYaoMinuetPianissimo", "AstraYaoCadenzaCascade", "EllenSawTeethTrimming")
    # E2: "When using each attack, Sharkboo causes Ellen to ADDITIONALLY gain 1 Shark's Gotta Bite": this comes on top of the stack Sharkboo's
    # attack already gives her (Trace), for every Sharkboo attack, including the follow-up that comes right after Ice Sea Diving.
    E2_EXTRA_STACKS = 1
    # The follow-up right after Ice Sea Diving is also a Sharkboo attack, so it gives the Trace stack too (+ the E2 stack = 2).
    # False = it only gives the E2 stack (1).
    E2_FOLLOWUP_TRACE_STACK = True

    # Relic Settings
    # First 12 entries are sub rolls: SPD, HP, ATK, DEF, HP%, ATK%, DEF%, BE%, EHR%, RES%, CR%, CD%
    # Last 4 entries are main stats: Body, Boots, Sphere, Rope

    def __init__(self, pos: int, role: Role, defaultTarget: int = -1, lc=None, r1=None, r2=None, pl=None, subs=None,
                 eidolon=0, targetPrio=Priority.DEFAULT, rotation=None) -> None:
        super().__init__(pos, role, defaultTarget, eidolon, targetPrio)
        self.lightcone = lc if lc else NoShiftsOnRainyDays(role,1)
        self.relic1 = r1 if r1 else TheEdaciousHeretic(role, 4)
        self.relic2 = None if self.relic1.setType == 4 else (r2 if r2 else None)
        self.planar = pl if pl else TheWondrousBananAmusementPark(role)
        self.relicStats = subs if subs else RelicStats(2, 2, 2, 2, 2, 3, 2, 2, 2, 2, 15, 6, StatTypes.CR_PERCENT, StatTypes.ATK_PERCENT,
                                                       StatTypes.DMG_PERCENT, StatTypes.ERR_PERCENT)
        self.rotation = rotation if rotation else ["E"]
        self.biteMarkID = -1
        self._advTriggers = 0
        self._pendingAdv = []
        self.holdAdvance = False
        self._talentActionId = -1
        self._talentRoles = set()
        self._iceSeaDivingActionId = -1
        self.RevelryInstant = 0
        self._extraTurnActive = False
        self._iceTurnsLeft = 0
        self._e2Pending = False
        self._e2CDActive = False

    def equip(self):
        bl, dbl, al, dl, hl, sl = super().equip()
        bl.append(Buff("EllenTraceSPD", StatTypes.SPD, 5, self.role))
        bl.append(Buff("EllenTraceCR", StatTypes.CR_PERCENT, 0.187, self.role))
        bl.append(Buff("EllenTraceDMG", StatTypes.DMG_PERCENT, 0.144, self.role))
        # Ice Sea Diving's Turns are tagged [BSC, EBSC]: BSC so every Basic ATK buff / Bite Mark applies, EBSC so these only apply to Ice Sea Diving
        if self.eidolon >= 1:
            bl.append(Buff("EllenE1IcePen", StatTypes.ICEPEN, 0.20, self.role, [AtkType.EBSC]))      # E1: +20% Ice RES PEN
        if self.eidolon >= 4:
            bl.append(Buff("EllenE4DefIgnore", StatTypes.SHRED, 0.24, self.role, [AtkType.EBSC]))    # E4: ignores 24% DEF
        if self.eidolon >= 6:
            bl.append(Buff("EllenE6IcePen", StatTypes.ICEPEN, 0.20, self.role, [AtkType.EBSC]))      # E6: +20% Ice RES PEN
        before = self.SharksGottaBite
        self.SharksGottaBite = min(self.SharksGottaBite + 3, 6)
        self.logStacks(before, 3, "Trace 2 (battle start)")
        return bl, dbl, al, dl, hl, sl

    def useBsc(self, enemyID=-1):
        bl, dbl, al, dl, tl, hl, sl = super().useBsc(enemyID)
        self.flushAdv(al)
        e5Mul = 1.1 if self.eidolon >= 5 else 1.0
        if self.SharksGottaBite >= 3:
            consumed = self.SharksGottaBite
            self.SharksGottaBite = 0
            self.buildIceSeaDiving(bl, dbl, al, tl, enemyID, consumed)
        else:
            tl.append(Turn(self.name, self.role, self.bestEnemy(enemyID), Targeting.SINGLE, [AtkType.BSC], [self.element],
                       [e5Mul, 0], [10, 0], 20, self.scaling, 1, "EllenBasic"))
        return bl, dbl, al, dl, tl, hl, sl

    def buildIceSeaDiving(self, bl, dbl, al, tl, enemyID=-1, consumed=0, zoned=False):
        """Ice Sea Diving. consumed = stacks it consumed (the caller already removed them). zoned = triggered by Zoned In on Zero: it does not
        consume stacks and instead bounces 3 x 200% ATK; its primary target prefers the Bite Mark enemy (always the case here)."""
        e5MulMain = 4.40 if self.eidolon >= 5 else 4.0
        e5MulSide = 2.64 if self.eidolon >= 5 else 2.40
        e5MulExtra = 2.2 if self.eidolon >= 5 else 2.0
        self._iceSeaDivingActionId = Character.actionId
        self.designateBiteMark()
        target = self.biteMarkID if self.biteMarkID != -1 else self.bestEnemy(enemyID)
        if self.biteMarkID != -1:
            dbl.append(self.biteMarkDebuff())
        if self._e2Pending:
            bl.append(Buff("EllenE2CD", StatTypes.CD_PERCENT, 0.40, self.role, [AtkType.EBSC]))
            self._e2Pending = False
            self._e2CDActive = True
        extras = 3 if zoned else max(0, consumed - 3)
        self._iceTurnsLeft = 1 + extras
        if zoned:
            logger.info(f"{self.name}: Ice Sea Diving (Zoned In on Zero) uses no Shark's Gotta Bite (stays at {self.SharksGottaBite}) | "
                        f"1 main hit + {extras} bounces")
        else:
            logger.info(f"{self.name}: Ice Sea Diving uses {consumed} Shark's Gotta Bite ({consumed} -> {self.SharksGottaBite}) | "
                        f"1 main hit + {extras} extra instance(s)" + (" | E1: advances 25%" if self.eidolon >= 1 and consumed >= 6 else ""))
        tl.append(Turn(self.name, self.role, target, Targeting.BLAST, [AtkType.BSC, AtkType.EBSC], [self.element],
                       [e5MulMain, e5MulSide], [20, 10], 20, self.scaling, 0, "EllenIceSeaDiving"))
        for _ in range(extras):
            tl.append(Turn(self.name, self.role, target, Targeting.SINGLE, [AtkType.BSC, AtkType.EBSC], [self.element],
                           [e5MulExtra, 0], [0, 0], 0, self.scaling, 0, "EllenIceSeaDivingExtra"))
        if self.eidolon >= 1 and consumed >= 6:
            al.append(Advance("EllenE1ADV", self.role, 0.25))

    # ---------------- Zoned In on Zero (Ellen + Astra Yao) ----------------
    @staticmethod
    def partner(name: str):
        return next((c for c in (Character._current_player_team or []) if c.name == name), None)

    @staticmethod
    def mergeInto(dst, src):
        for d, s in zip(dst, src):
            d.extend(s)

    def markedTarget(self) -> int:
        """Attacks triggered by Zoned In on Zero prefer the enemy with "Bite Mark"."""
        return self.biteMarkID if self.biteMarkID != -1 else self.bestEnemy(-1)

    def zonedIceSeaDiving(self):
        """Ice Sea Diving triggered by Zoned In on Zero: consumes no stacks, bounces 3 x 200% ATK."""
        bl, dbl, al, dl, tl, hl, sl = super().useBsc(-1)
        self.buildIceSeaDiving(bl, dbl, al, tl, -1, 0, zoned=True)
        return bl, dbl, al, dl, tl, hl, sl

    def zonedSawTeethTrimming(self):
        bl, dbl, al, dl, tl, hl, sl = super().useBsc(-1)
        e5MulMain = 4.40 if self.eidolon >= 5 else 4.0
        e5MulSide = 2.64 if self.eidolon >= 5 else 2.40
        self.designateBiteMark()
        if self.biteMarkID != -1:
            dbl.append(self.biteMarkDebuff())
        tl.append(Turn(self.name, self.role, self.markedTarget(), Targeting.BLAST, [AtkType.BSC], [self.element],
                       [e5MulMain, e5MulSide], [10, 0], 20, self.scaling, 0, "EllenSawTeethTrimming"))
        al.extend(self.gainStacks(1, "Saw Teeth Trimming (Zoned In on Zero)"))
        return bl, dbl, al, dl, tl, hl, sl

    def zonedAfterAstraYaoUlt(self):
        """After Astra Yao's Ultimate: Saw Teeth Trimming (+1 stack), and after that attack ends Ice Sea Diving 1 more time."""
        out = self.zonedSawTeethTrimming()
        self.mergeInto(out, self.zonedIceSeaDiving())
        return out

    def logStacks(self, before: int, amount: int, reason: str, advances: int = 0):
        gained = self.SharksGottaBite - before
        text = f"{self.name}: Shark's Gotta Bite {before} -> {self.SharksGottaBite} (+{gained}"
        text += f", {amount - gained} over the limit of 6)" if gained < amount else ")"
        if advances:
            text += f" | Trace 2: advances 10% x{advances}"
        logger.info(text + f" | {reason}")

    def gainStacks(self, amount: int = 1, reason: str = "") -> list:
        adv = []
        before = self.SharksGottaBite
        for _ in range(amount):
            if self.SharksGottaBite < 6:
                self.SharksGottaBite += 1
            elif self._advTriggers < 2:
                self._advTriggers += 1
                adv.append(Advance("EllenTrace2ADV", self.role, 0.10))
        if amount > 0:
            self.logStacks(before, amount, reason or "?", len(adv))
        return adv

    def talentGain(self, turn: Turn, result: Result) -> list:
        if turn.moveName in bonusDMG or turn.moveName in self.ZonedInMoves or turn.targeting == Targeting.NA:
            return []
        if not any(t in self.Valid_types for t in turn.atkType):
            return []
        if not result.enemiesHit or result.TotalDamage <= 0:
            return []
        if Character.actionId != self._talentActionId:
            self._talentActionId = Character.actionId
            self._talentRoles = set()
        if turn.charRole in self._talentRoles:
            return []
        self._talentRoles.add(turn.charRole)
        return self.gainStacks(1, f"Talent: {turn.moveName} ({turn.charRole.name})")

    def biteMarkDebuff(self):
        e3Vuln = 0.22 if self.eidolon >= 3 else 0.20
        return Debuff("EllenBiteMark", self.role, StatTypes.VULN, e3Vuln, self.biteMarkID, [AtkType.BSC], 999, 1, Targeting.SINGLE)

    def takeTurn(self) -> str:
        self.holdAdvance = True
        self._advTriggers = 0
        if self.eidolon >= 1:
            self._pendingAdv.extend(self.gainStacks(4, "E1 (start of her turn)"))
        return "A" if self.SharksGottaBite >= 3 else "E"

    def flushAdv(self, al: list):
        al.extend(self._pendingAdv)
        self._pendingAdv = []

    def designateBiteMark(self, preferredID=-1):
        if self.biteMarkID != -1:
            return
        if preferredID != -1:
            self.biteMarkID = preferredID
        elif self.enemyStatus:
            self.biteMarkID = max(self.enemyStatus, key=lambda e: e.currHP).enemyID

    def useSkl(self, enemyID=-1):
        bl, dbl, al, dl, tl, hl, sl = super().useSkl(enemyID)
        self.flushAdv(al)
        e3Main = 4.40 if self.eidolon >= 3 else 4.0
        e3Side = 2.64 if self.eidolon >= 3 else 2.40
        al.extend(self.gainStacks(1, "Skill"))
        self.designateBiteMark()
        target = self.biteMarkID if self.biteMarkID != -1 else self.bestEnemy(enemyID)
        if self.biteMarkID != -1:
            dbl.append(self.biteMarkDebuff())
        tl.append(Turn(self.name, self.role, target, Targeting.BLAST, [AtkType.SKL], [self.element],
                       [e3Main, e3Side], [20, 10], 30, self.scaling, -1, "EllenSkill"))
        return bl, dbl, al, dl, tl, hl, sl

    def useUlt(self, enemyID=-1):
        bl, dbl, al, dl, tl, hl, sl = super().useUlt(enemyID)
        self.currEnergy = self.currEnergy - self.ultCost
        e5MulMain = 4.40 if self.eidolon >= 5 else 4.0
        e5MulSingle = 2.64 if self.eidolon >= 5 else 2.40
        tl.append(Turn(self.name, self.role, self.bestEnemy(enemyID), Targeting.AOE, [AtkType.ULT], [self.element],
                       [e5MulMain, 0], [20, 0], 5, self.scaling, 0, "EllenUlt"))
        tl.append(Turn(self.name, self.role, self.BiteMarkTarget, Targeting.SINGLE, [AtkType.ULT], [self.element],
                       [e5MulSingle, 0], [0, 0], 0, self.scaling, 0, "EllenUltExtra"))
        if self.eidolon >= 6:    # E6: gains 1 "Revelry Instant" after the Ultimate (max 2)
            self.RevelryInstant = min(2, self.RevelryInstant + 1)
        astra = self.partner("AstraYao")
        if astra is not None:
            # Zoned In on Zero: (Crowd Control dispel not modelled) she automatically uses Ice Sea Diving 1 time, then Astra Yao's
            # Minuet Pianissimo (a Blast Basic ATK) is triggered immediately. It is only triggered, like the Sharkboo follow-up: Astra Yao
            # is NOT advanced and gets no extra turn in the simulation (an Ultimate can be inserted anyway).
            self.mergeInto((bl, dbl, al, dl, tl, hl, sl), self.zonedIceSeaDiving())
            self.mergeInto((bl, dbl, al, dl, tl, hl, sl), astra.zonedMinuetPianissimo(self.markedTarget()))
        return bl, dbl, al, dl, tl, hl, sl

    def ownTurn(self, turn: Turn, result: Result):
        bl, dbl, al, dl, tl, hl, sl = super().ownTurn(turn, result)
        if turn.moveName not in ("EllenIceSeaDiving", "EllenIceSeaDivingExtra"):
            al.extend(self.talentGain(turn, result))
        else:
            self._iceTurnsLeft -= 1
            if self._iceTurnsLeft == 0:
                if self._e2CDActive:
                    bl.append(Buff("EllenE2CD", StatTypes.CD_PERCENT, 0, self.role, [AtkType.EBSC]))
                    self._e2CDActive = False
                out = (bl, dbl, al, dl, tl, hl, sl)
                if self.eidolon >= 2:
                    out = self.mergeActions(out, self.useFua(-1, True))
                if self._extraTurnActive:
                    # the E6 extra turn's Ice Sea Diving is over: the extra turn ends, so the next "Revelry Instant" (if any) is used
                    self._extraTurnActive = False
                    if self.eidolon >= 6 and self.RevelryInstant > 0:
                        out = self.mergeActions(out, self.revelryExtraTurn())
                return out
        if result.turnName == "SharkbooGoGo":
            return self.mergeActions((bl, dbl, al, dl, tl, hl, sl), self.useFua(-1))
        return bl, dbl, al, dl, tl, hl, sl

    def allyTurn(self, turn: Turn, result: Result):
        bl, dbl, al, dl, tl, hl, sl = super().allyTurn(turn, result)
        al.extend(self.talentGain(turn, result))
        if turn.moveName == "SharkbooGoGo":
            return self.mergeActions((bl, dbl, al, dl, tl, hl, sl), self.useFua(-1))
        return bl, dbl, al, dl, tl, hl, sl

    def revelryExtraTurn(self):
        self.RevelryInstant -= 1
        al0 = list(self.gainStacks(6, "Revelry Instant (extra turn)"))
        out = self.useBsc(-1)
        out[2][:0] = al0
        self._extraTurnActive = any(t.moveName == "EllenIceSeaDiving" for t in out[4])
        return out

    @staticmethod
    def mergeActions(first, second):
        return tuple(list(a) + list(b) for a, b in zip(first, second))

    def useFua(self, enemyID=-1, forceStack=False):
        bl, dbl, al, dl, tl, hl, sl = super().useFua(enemyID)
        e3Mul = 6.60 if self.eidolon >= 3 else 6.00
        tl.append(Turn(self.name, self.role, self.BiteMarkTarget, Targeting.SINGLE, [AtkType.FUA], [self.element],
                       [e3Mul, 0], [10, 0], 0, self.scaling, 0, "EllenFUA"))
        # forceStack = the E2 follow-up that comes right after Ice Sea Diving (same action as the dive)
        if forceStack:
            traceStack = 1 if self.E2_FOLLOWUP_TRACE_STACK else 0
        else:
            traceStack = 1 if Character.actionId != self._iceSeaDivingActionId else 0
        e2Stack = self.E2_EXTRA_STACKS if self.eidolon >= 2 else 0
        if traceStack + e2Stack > 0:
            parts = ([f"Sharkboo +{traceStack}"] if traceStack else []) + ([f"E2 +{e2Stack}"] if e2Stack else [])
            al.extend(self.gainStacks(traceStack + e2Stack, "Follow-up (EllenFUA" + (", after Ice Sea Diving" if forceStack else "") +
                                      "): " + ", ".join(parts)))
        if self.eidolon >= 2:
            self._e2Pending = True
        return bl, dbl, al, dl, tl, hl, sl

    def handleSpecialStart(self, specialRes: Special):
        bl, dbl, al, dl, tl, hl, sl = super().handleSpecialStart(specialRes)
        self.holdAdvance = False
        BiteTarget = specialRes.attr1
        AlliesBuff = specialRes.attr2

        if self.Tech:
            self.Tech = False
            al.extend(self.gainStacks(3, "Technique"))
            tl.append(Turn(self.name, self.role, -1, Targeting.AOE, [AtkType.TECH], [self.element],
                           [0.50, 0], [0, 0], 10, self.scaling, 0, "EllenTech"))
            tl.append(Turn(self.name, self.role, -1, Targeting.SINGLE, [AtkType.TECH], [self.element],
                           [0, 0], [20, 0], 0, self.scaling, 0, "EllenTech"))
        if self.biteMarkID == -1:
            self.designateBiteMark(BiteTarget if BiteTarget is not None else -1)
            if self.biteMarkID != -1:
                dbl.append(self.biteMarkDebuff())
        if self.biteMarkID != -1:
            self.BiteMarkTarget = self.biteMarkID

        allies = self.Trace1_allies if self.Trace1_allies is not None else AlliesBuff
        allies = max(0, min(2, int(allies or 0)))
        bl.append(Buff("EllenTrace1CD", StatTypes.CD_PERCENT, 0.64 * allies, self.role))
        bl.append(Buff("EllenTrace1DMG", StatTypes.DMG_PERCENT, 0.48 if allies >= 2 else 0, self.role))

        return bl, dbl, al, dl, tl, hl, sl

    def handleSpecialEnd(self, specialRes: Special):
        bl, dbl, al, dl, tl, hl, sl = super().handleSpecialEnd(specialRes)
        if bool(getattr(specialRes, "attr1", False)) and self.eidolon >= 6 and self.RevelryInstant > 0 and not self._extraTurnActive:
            return self.mergeActions((bl, dbl, al, dl, tl, hl, sl), self.revelryExtraTurn())
        return bl, dbl, al, dl, tl, hl, sl