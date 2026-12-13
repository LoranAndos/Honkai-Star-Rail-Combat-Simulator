import logging
from argparse import Action
from unittest.mock import DEFAULT
from wsgiref.handlers import CGIHandler

import Character
import Turn_Text
from Character import *
from Enemy import Enemy, KILL_ENERGY, FINITE_ENEMY_HP
from HPChecks import *
from Attributes import *
from Healing import *
from Shields import *
from Lightcone import Lightcone
from Memosprite import Memosprite
from Summons import *
from Memosprites import Mem
from Trackers import *
from random import randrange

logger = logging.getLogger(__name__)
_current_combat_enemy_team = None


def initializeCombatContext(playerTeam: list[Character], enemyTeam: list[Enemy]) -> None:
    Character.set_combat_context(enemyTeam, playerTeam)

    # Register all Elation characters for priority tracking
    for char in playerTeam:
        if hasattr(char, 'path') and char.path == Path.ELATION:
            Character.register_elation_character(char)

    logger.debug(f"Combat context initialized: {len(enemyTeam)} enemies, Elation team registered")


def handleBangerConversions(buffList: list[Buff], playerTeam: list[Character]) -> list[Buff]:
    evanescia = findCharName(playerTeam, "Evanescia")
    if not evanescia:
        return buffList  # No conversion if Evanescia not in team

    newBuffsToAdd = []

    # Scan for Banger buffs from lower-priority teammates
    for buff in buffList:
        # Only process Banger buffs that are NOT for Evanescia
        if buff.buffType == StatTypes.BANGER and buff.target != evanescia.role:
            if getattr(buff, 'bangerConverted', False):
                continue

            source_char = findCharRole(playerTeam, buff.target)

            if buff.name.startswith("TalentBangerFromEnergy_"):
                buff.bangerConverted = True
                continue

            # Check if source is an Elation character with lower participation ID
            if source_char and hasattr(source_char, 'elationParticipationID'):
                if source_char.elationParticipationID < evanescia.elationParticipationID:
                    # Convert 50% of their Banger to Evanescia's
                    convertedAmount = int(buff.val * 1)
                    bl = []
                    evanescia.receiveBangerFromTeammate(convertedAmount, source_char.name, bl)
                    newBuffsToAdd.extend(bl)

                    buff.bangerConverted = True

                    logger.info(f"BANGER > {evanescia.name} converted {convertedAmount} Banger from {source_char.name}")

    # Add converted Banger buffs to the list
    if newBuffsToAdd:
        buffList = addBuffs(buffList, newBuffsToAdd)

    return buffList

def handleBangerExpiry(buffList: list[Buff], playerTeam: list[Character]) -> list[Buff]:
    """When a teammate's Banger buff is about to expire (turns == 1),
    Evanescia gains 50% of that Banger amount as both Banger and Energy.
    Must be called BEFORE tickBuffs so the expiring buffs are still present.
    """
    evanescia = findCharName(playerTeam, "Evanescia")
    if not evanescia:
        return buffList

    newBuffsToAdd = []

    for buff in buffList:
        # Only process Banger buffs belonging to non-Evanescia teammates
        if (buff.buffType == StatTypes.BANGER
                and buff.target != evanescia.role
                and buff.name != "BangerStartBattle"
                and buff.turns <= 1):

            # Skip if already flagged to avoid double-processing
            if getattr(buff, 'bangerExpired', False):
                continue

            expiryAmount = int(buff.val)
            if expiryAmount <= 0:
                continue

            bl = []
            evanescia.receiveBangerFromExpiration(expiryAmount, buff.name, bl)
            newBuffsToAdd.extend(bl)

            # Mark so this buff isn't processed again if tickBuffs hasn't removed it yet
            buff.bangerExpired = True

            logger.info(
                f"BANGER > {evanescia.name} gained {expiryAmount} Banger+Energy "
                f"from expired buff '{buff.name}' (target: {buff.target})")

    if newBuffsToAdd:
        buffList = addBuffs(buffList, newBuffsToAdd)

    return buffList

def manualPrint(prnt, msg: any):
    print(msg) if prnt else 0

def getBuffNames(lst: list) -> list:
    return [entry.name for entry in lst]

def getDebuffNames(lst: list) -> list:
    return [entry.name for entry in lst]

def parseBuffs(lst: list[Buff], playerTeam: list[Character]) -> list:
    buffList = []
    for buff in lst:
        if buff.target == Role.ALL: #teamwide buff, need to add 4 instances
            for char in playerTeam:
                target = char.role if (buff.tickDown == Role.SELF) else buff.tickDown
                buffList.append(Buff(buff.name, buff.buffType, buff.val, char.role, buff.atkType, buff.turns, buff.stackLimit, target, buff.tdType, buff.reqBroken))
        elif buff.target == Role.TEAM:
            if buff.name == "HMCE4BuffBE":
                excludeRole = findCharName(playerTeam, "HarmonyMC").role
            else:
                excludeRole = None
            for char in playerTeam:
                if char.role == excludeRole:
                    continue
                target = char.role if (buff.tickDown == Role.SELF) else buff.tickDown
                buffList.append(Buff(buff.name, buff.buffType, buff.val, char.role, buff.atkType, buff.turns, buff.stackLimit, target, buff.tdType, buff.reqBroken))
        else: #single target buff, only add one instance
            target = buff.target if (buff.tickDown == Role.SELF) else buff.tickDown
            buffList.append(Buff(buff.name, buff.buffType, buff.val, buff.target, buff.atkType, buff.turns, buff.stackLimit, target, buff.tdType, buff.reqBroken))
    return buffList

def parseDebuffs(lst: list[Debuff], enemyTeam: list[Enemy], defaultEnemyID: int = 0) -> list[Debuff]:
    """Parse raw debuffs into per-enemy debuff instances.

    targeting=AOE        → applies to all enemies (old Role.ALL behaviour)
    targeting=BLAST      → main target + adjacent
    targeting=SINGLE     → main target only
    target=-1            → uses defaultEnemyID (the best/default target)
    target=int >= 0      → uses that specific enemy ID
    Role.ALL as target   → treated as AOE for backwards compatibility
    """
    debuffList = []
    for d in lst:
        # Resolve target enemy ID
        if d.target == Role.ALL or d.targeting == Targeting.AOE:
            # AOE: apply to all enemies
            for i in range(len(enemyTeam)):
                newDebuff = Debuff(d.name, d.charRole, d.debuffType, d.val, i, d.atkType,
                                   d.turns, d.stackLimit, d.targeting, d.isDot, d.dotSplit, d.isBlast, d.validFor)
                newDebuff.dotMul = d.dotSplit[0]
                debuffList.append(newDebuff)

        elif d.targeting == Targeting.BLAST:
            # Blast: main target + adjacent
            mainID = defaultEnemyID if (d.target == -1 or isinstance(d.target, Role)) else d.target
            mainEnemy = enemyTeam[mainID]
            newDebuff = Debuff(d.name, d.charRole, d.debuffType, d.val, mainID, d.atkType,
                               d.turns, d.stackLimit, d.targeting,d.isDot, d.dotSplit, d.isBlast, d.validFor)
            newDebuff.dotMul = d.dotSplit[0]
            debuffList.append(newDebuff)
            if mainEnemy.hasAdj():
                for adjID in mainEnemy.adjacent:
                    newDebuff = Debuff(d.name, d.charRole, d.debuffType, d.val, adjID, d.atkType,
                                       d.turns, d.stackLimit, d.targeting, d.isDot, d.dotSplit, d.isBlast, d.validFor)
                    newDebuff.dotMul = d.dotSplit[1]
                    debuffList.append(newDebuff)

        else:
            # Single target (default)
            targetID = defaultEnemyID if (d.target == -1 or isinstance(d.target, Role)) else d.target
            newDebuff = Debuff(d.name, d.charRole, d.debuffType, d.val, targetID, d.atkType,
                               d.turns, d.stackLimit, d.targeting,d.isDot, d.dotSplit, d.isBlast, d.validFor)
            newDebuff.dotMul = d.dotSplit[0]
            debuffList.append(newDebuff)

    return debuffList

def parseAdvance(lst: list[Advance], playerTeam: list[Character]) -> list[Advance]:
    advList = []
    for adv in lst:
        if adv.targetRole == Role.ALL: # Team wide advance
            for char in playerTeam:
                advList.append(Advance(adv.name, char.role, adv.advPercent))
        else: # Single advance
            advList.append(adv)
    return advList

def parseDelay(lst: list[Delay], enemyTeam: list[Enemy]) -> list[Delay]:
    delayList = []
    for delay in lst:
        if delay.target == Role.ALL:
            for enemy in enemyTeam:
                delayList.append(Delay(delay.name, delay.delayPercent, enemy.enemyID, delay.reqBroken, delay.stackable))
        else:
            delayList.append(delay)
    return delayList

def parseTurns(lst: list[Turn], playerTeam: list[Character]) -> list[Turn]:
    turnList = []
    for turn in lst:
        if turn.charRole == Role.ALL:
            for char in playerTeam:
                turnList.append(Turn(turn.charName, char.role, turn.targetID, turn.targeting, turn.atkType, turn.element, turn.dmgSplit, turn.brkSplit, turn.errGain, turn.scaling, turn.spChange, turn.moveName))
        elif turn.charRole == Role.TEAM:
            for char in playerTeam:
                if char.name == turn.charName:
                    continue
                turnList.append(Turn(turn.charName, char.role, turn.targetID, turn.targeting, turn.atkType, turn.element, turn.dmgSplit, turn.brkSplit, turn.errGain, turn.scaling, turn.spChange, turn.moveName))
        else:
            turnList.append(turn)
    return turnList

def addDelay(currList: list[Delay], newList: list[Delay]) -> list[Delay]:
    def checkValidAdd(delayToCheck: Delay, currDelayList: list[Delay]) -> bool:
        return all(delayToCheck.name != existingDelay.name or delayToCheck.stackable or delayToCheck.target != existingDelay.target for existingDelay in currDelayList)

    for delay in newList:
        if checkValidAdd(delay, currList):
            currList.append(delay)

    return currList

def addAdvance(currList: list[Advance], newList: list[Advance]) -> list[Advance]:
    currList.extend(newList)
    return currList

def addBuffs(currList: list, newList: list) -> list:
    # Build a dict of existing buffs keyed by (name, target) for O(1) lookup
    buffDict = {(b.name, b.target): i for i, b in enumerate(currList)}

    # Deduplicate newList first — keep only last entry per (name, target)
    deduped = {}
    for buff in newList:
        deduped[(buff.name, buff.target)] = buff
    newList = list(deduped.values())

    for buff in newList:
        key = (buff.name, buff.target)
        if key in buffDict:
            idx = buffDict[key]
            currList[idx].val = buff.val
            if not currList[idx].atMaxStacks():
                currList[idx].incStack()
            currList[idx].refreshTurns()
        else:
            buffDict[key] = len(currList)  # track new index
            currList.append(buff)

    return currList

    # Deduplicate newList first — keep only the last entry per (name, target) pair
    deduped = {}
    for buff in newList:
        deduped[(buff.name, buff.target)] = buff
    newList = list(deduped.values())

    for buff in newList:
        check, buffID = checkValidAdd(buff, currList)
        if check:
            currList.append(buff)
        else:
            if not currList[buffID].atMaxStacks():
                currList[buffID].incStack()
            currList[buffID].refreshTurns()
    return currList

def findBuffs(charRole: Role, buffType: StatTypes, buffList: list[Buff]) -> list:
    return [x for x in buffList if (x.buffType == buffType and x.target == charRole)]

def sumBuffs(buffList: list[Buff]):
    return sum([x.getBuffVal() for x in buffList])

def getCharSPD(char, buffList):
    # A unit may fully define its own action-bar speed (off-field memosprites, countdown-driven memosprites, Fever...)
    spdOverride = getattr(char, "spdOverride", None)
    if callable(spdOverride):
        overrideSPD = spdOverride()
        if overrideSPD is not None:
            return overrideSPD
    if char.isSummon() and char.name != "Fuyuan" and char.name != "InfiniteFury" and char.name != "Numby":
        spdFlat = sumBuffs(findBuffs(char.role, StatTypes.SPD, buffList))
        spdPercent = sumBuffs(findBuffs(char.role, StatTypes.SPD_PERCENT, buffList))
        return char.baseSPD * (1 + spdPercent) + spdFlat  # ← use baseSPD not currSPD
    elif char.isSummon() and (char.name == "Fuyuan" or char.name == "InfiniteFury" or char.name == "Numby"):
        return char.baseSPD
    baseSPD = char.baseSPD
    spdPercent = sumBuffs(findBuffs(char.role, StatTypes.SPD_PERCENT, buffList))
    spdFlat = sumBuffs(findBuffs(char.role, StatTypes.SPD, buffList)) + char.getSPD()
    return baseSPD * (1 + spdPercent) + spdFlat

def getCharATK(char: Character, lightcone: Lightcone, buffList: list[Buff]) -> float:
    """ATK of any character, whatever it scales on (Character.getBaseStat reads the relic stats of the character's OWN scaling only)."""
    atkPercent = sumBuffs(findBuffs(char.role, StatTypes.ATK_PERCENT, buffList))
    atkFlat = sumBuffs(findBuffs(char.role, StatTypes.ATK, buffList))
    relicMul, relicFlat = 0.0, 0.0
    relicStats = getattr(char, "relicStats", None)
    if relicStats is not None:
        relicMul, relicFlat = relicStats.getScalingValue(Scaling.ATK)
    return (char.baseATK + lightcone.baseATK) * (1 + atkPercent + relicMul) + atkFlat + relicFlat

def getCharMaxHP(char: Character, lightcone: Lightcone ,buffList: list[Buff]) -> float:
    baseHP= char.baseHP
    baseLcHP = lightcone.baseHP
    HPPercent = sumBuffs(findBuffs(char.role, StatTypes.HP_PERCENT, buffList)) + char.getHPPercent()
    HPFlat = sumBuffs(findBuffs(char.role,StatTypes.HP, buffList)) + char.getHPFlat()
    if getattr(char, "isMemosprite", False):
        # A memosprite's Max HP is derived from its memomaster's Max HP: the memosprite class defines the formula
        # (inheritMaxHP). Buff-only HP% / flat HP on the memosprite itself are passed in (gear is NOT: it is not the memosprite's).
        master = findMemoMaster(Character._current_player_team or [], char)
        if master is not None and hasattr(char, "inheritMaxHP"):
            masterHP = getCharMaxHP(master, master.lightcone, buffList)
            buffHPPercent = sumBuffs(findBuffs(char.role, StatTypes.HP_PERCENT, buffList))
            buffHPFlat = sumBuffs(findBuffs(char.role, StatTypes.HP, buffList))
            inherited = char.inheritMaxHP(masterHP, buffHPPercent, buffHPFlat)
            if inherited is not None:
                return inherited
    return ((baseHP + baseLcHP)*(1 + HPPercent) + HPFlat)

def initCharCurrentHP_MaxHp(playerTeam: list[Character], buffList: list[Buff]):
    for char in playerTeam:
        char.maxHP = getCharMaxHP(char, char.lightcone, buffList)
        char.currHP = getCharMaxHP(char, char.lightcone, buffList)

def parseHealing(lst: list[Healing], playerTeam: list[Character], buffList: list[Buff] = None) -> list[Healing]:
    HealingList = []
    HpList = []
    for character in playerTeam:
        HpList.append(character.currHP)
    LowestHp = min(HpList)
    NumberLowestHp = HpList.index(LowestHp)
    for Heal in lst:
        if Heal.target == Role.ALL:
            if Heal.targeting == Targeting.AOE: #teamwide Heal
                for char in playerTeam:
                    HealingList.append(Healing(Heal.name,Heal.val,Heal.scaling,Heal.target,Heal.applier,Heal.targeting))
            elif Heal.targeting == Targeting.BLAST:
                for i in range(len(playerTeam)):
                    if i == NumberLowestHp and NumberLowestHp > 0:
                        HealingList.append(Healing(Heal.name, [Heal.val[0]], Heal.scaling, Heal.target, Heal.applier, Heal.targeting))
                        HealingList.append(Healing(Heal.name, [Heal.val[0]], Heal.scaling, Heal.target, Heal.applier, Heal.targeting))
                        HealingList.append(Healing(Heal.name, [Heal.val[0]], Heal.scaling, Heal.target, Heal.applier, Heal.targeting))
                    elif i == NumberLowestHp and NumberLowestHp == 0:
                        HealingList.append(Healing(Heal.name, [Heal.val[0]], Heal.scaling, Heal.target, Heal.applier, Heal.targeting))
                        HealingList.append(Healing(Heal.name, [Heal.val[0]], Heal.scaling, Heal.target, Heal.applier, Heal.targeting))
                    elif i == NumberLowestHp and NumberLowestHp == len(playerTeam):
                        HealingList.append(Healing(Heal.name, [Heal.val[0]], Heal.scaling, Heal.target, Heal.applier, Heal.targeting))
                        HealingList.append(Healing(Heal.name, [Heal.val[0]], Heal.scaling, Heal.target, Heal.applier, Heal.targeting))
                    else:
                        HealingList.append(Healing(Heal.name, [Heal.val[0]], Heal.scaling, Heal.target, Heal.applier, Heal.targeting))
            else:
                for i in (range(len(playerTeam))):
                    if i == NumberLowestHp:
                        HealingList.append(Healing(Heal.name, [Heal.val[0]], Heal.scaling, Heal.target, Heal.applier, Heal.targeting))
                    else:
                        HealingList.append(Healing(Heal.name, [0], Heal.scaling, Heal.target, Heal.applier, Heal.targeting))
        elif Heal.target != Role.ALL:
            for character in playerTeam:
                if character.role == Heal.target:
                    HealingList.append(Healing(Heal.name, [Heal.val[0]], Heal.scaling, Heal.target, Heal.applier, Heal.targeting))
                else:
                    HealingList.append((Healing(Heal.name, [0], Heal.scaling, Heal.target, Heal.applier, Heal.targeting)))

    return HealingList

def addHealing(currList: list[Healing], newList: list[Healing]) -> list[Healing]:
    for Heal in newList:
        currList.append(Heal)
    return currList

def parseShield(lst: list[Shield], playerTeam: list[Character]) -> list[Shield]:
    """Expand raw Shield entries into one resolved Shield instance per affected
    character, mirroring parseHealing's AOE/BLAST/SINGLE/Role logic exactly —
    but for BLAST and SINGLE targeting uses lowest *shield HP* instead of
    lowest *character HP* to determine the primary target."""
    ShieldList = []

    # Build shield-HP list in playerTeam order (mirrors HpList in parseHealing)
    ShieldHpList = [c.getTotalShieldHP() for c in playerTeam]
    LowestShieldHp = min(ShieldHpList)
    NumberLowestShieldHp = ShieldHpList.index(LowestShieldHp)

    for shield in lst:
        if shield.target == Role.ALL:
            if shield.targeting == Targeting.AOE:
                # Full shield to every character
                for char in playerTeam:
                    ShieldList.append(Shield(shield.name, shield.val, shield.scaling, char.role, shield.applier,
                                             shield.targeting, shield.capMultiplier, shield.isDefining,
                                             shield.turns, shield.tickDown, shield.tdType, shield.atkType))
            elif shield.targeting == Targeting.BLAST:
                # Full shield to lowest-shield-HP target + adjacent; full to others too
                for i in range(len(playerTeam)):
                    if i == NumberLowestShieldHp and NumberLowestShieldHp > 0:
                        ShieldList.append(Shield(shield.name, shield.val, shield.scaling, playerTeam[i].role, shield.applier,
                                                 shield.targeting, shield.capMultiplier, shield.isDefining,
                                                 shield.turns, shield.tickDown, shield.tdType, shield.atkType))
                        ShieldList.append(Shield(shield.name, shield.val, shield.scaling, playerTeam[i].role, shield.applier,
                                                 shield.targeting, shield.capMultiplier, shield.isDefining,
                                                 shield.turns, shield.tickDown, shield.tdType, shield.atkType))
                        ShieldList.append(Shield(shield.name, shield.val, shield.scaling, playerTeam[i].role, shield.applier,
                                                 shield.targeting, shield.capMultiplier, shield.isDefining,
                                                 shield.turns, shield.tickDown, shield.tdType, shield.atkType))
                    elif i == NumberLowestShieldHp and NumberLowestShieldHp == 0:
                        ShieldList.append(Shield(shield.name, shield.val, shield.scaling, playerTeam[i].role, shield.applier,
                                                 shield.targeting, shield.capMultiplier, shield.isDefining,
                                                 shield.turns, shield.tickDown, shield.tdType, shield.atkType))
                        ShieldList.append(Shield(shield.name, shield.val, shield.scaling, playerTeam[i].role, shield.applier,
                                                 shield.targeting, shield.capMultiplier, shield.isDefining,
                                                 shield.turns, shield.tickDown, shield.tdType, shield.atkType))
                    elif i == NumberLowestShieldHp and NumberLowestShieldHp == len(playerTeam):
                        ShieldList.append(Shield(shield.name, shield.val, shield.scaling, playerTeam[i].role, shield.applier,
                                                 shield.targeting, shield.capMultiplier, shield.isDefining,
                                                 shield.turns, shield.tickDown, shield.tdType, shield.atkType))
                        ShieldList.append(Shield(shield.name, shield.val, shield.scaling, playerTeam[i].role, shield.applier,
                                                 shield.targeting, shield.capMultiplier, shield.isDefining,
                                                 shield.turns, shield.tickDown, shield.tdType, shield.atkType))
                    else:
                        ShieldList.append(Shield(shield.name, shield.val, shield.scaling, playerTeam[i].role, shield.applier,
                                                 shield.targeting, shield.capMultiplier, shield.isDefining,
                                                 shield.turns, shield.tickDown, shield.tdType, shield.atkType))
            else:
                # SINGLE: full shield only to lowest-shield-HP character, zero to others
                for i in range(len(playerTeam)):
                    if i == NumberLowestShieldHp:
                        ShieldList.append(Shield(shield.name, shield.val, shield.scaling, playerTeam[i].role, shield.applier,
                                                 shield.targeting, shield.capMultiplier, shield.isDefining,
                                                 shield.turns, shield.tickDown, shield.tdType, shield.atkType))
                    else:
                        ShieldList.append(Shield(shield.name, [0, 0] if isinstance(shield.val, list) else 0,
                                                 shield.scaling, playerTeam[i].role, shield.applier,
                                                 shield.targeting, shield.capMultiplier, shield.isDefining,
                                                 shield.turns, shield.tickDown, shield.tdType, shield.atkType))
        elif shield.target != Role.ALL:
            # Explicit role target: full shield to matching character, zero to others
            for character in playerTeam:
                if character.role == shield.target:
                    ShieldList.append(Shield(shield.name, shield.val, shield.scaling, shield.target, shield.applier,
                                             shield.targeting, shield.capMultiplier, shield.isDefining,
                                             shield.turns, shield.tickDown, shield.tdType, shield.atkType))
                else:
                    ShieldList.append(Shield(shield.name, [0, 0] if isinstance(shield.val, list) else 0,
                                             shield.scaling, character.role, shield.applier,
                                             shield.targeting, shield.capMultiplier, shield.isDefining,
                                             shield.turns, shield.tickDown, shield.tdType, shield.atkType))

    return ShieldList

def addShield(currList: list[Shield], newList: list[Shield]) -> list[Shield]:
    for shield in newList:
        currList.append(shield)
    return currList

def getMulSHD(character: Character, shieldEntry: Shield, buffList: list[Buff]) -> float:
    """Sum StatTypes.SHD_PERCENT buffs on the applying character (filtered by
    the shield's atkType, mirroring how buff-filtering works for scaling
    lookups) and return the resulting multiplier (1 + sum). This boosts the
    amount of shield HP granted by the APPLIER, the same way OGH_PERCENT
    boosts outgoing healing."""
    shd = sum(buff.getBuffVal() for buff in buffList
              if buff.target == character.role
              and buff.buffType == StatTypes.SHD_PERCENT
              and checkValidList(shieldEntry.atkType, buff.atkType))
    return 1 + shd

def getShieldGrantedAmount(character: Character, shieldEntry: Shield, buffList: list[Buff], turn: Turn) -> float:
    """Compute how much shield HP a single Shield entry grants.

    val can be:
      - float : pure percent or flat depending on scaling
      - [percentVal, flatVal] : percent portion scaled by stat + flat bonus added directly
        (mirrors how Healing.val works: val[0] * scaling_multiplier + val[1])

    The result is scaled by the applying character's SHD_PERCENT ("Shield
    Boost") buffs, the same way Outgoing Healing Boost scales Healing.
    """
    isList = isinstance(shieldEntry.val, (list, tuple))
    percentVal = shieldEntry.val[0] if isList else shieldEntry.val
    flatVal    = shieldEntry.val[1] if isList else 0.0
    shdMul = getMulSHD(character, shieldEntry, buffList)

    if shieldEntry.scaling == Scaling.Other:
        return (percentVal + flatVal) * shdMul
    elif shieldEntry.scaling == Scaling.MAXHP:
        return (percentVal * character.maxHP + flatVal) * shdMul
    else:
        scalingMul = getBaseValue(character, buffList, turn)
        return (percentVal * scalingMul + flatVal) * shdMul

def applyShields(shieldEntries: list[Shield], playerTeam: list[Character], buffList: list[Buff], turn: Turn = None,
                 dmgTracker: DmgTracker = None) -> list[Shield]:
    """Apply each resolved Shield entry to its target character's persistent
    shield list (character.shields), creating a new Shield or topping up an
    existing same-named one. The granted amount scales off the APPLIER's
    stats/buffs (matching how Healing computes Scaling_Multiplier), not the
    target's. The `turn` parameter is optional/ignored for scaling purposes;
    a fresh placeholder Turn matching each shield entry's own .scaling and
    .atkType is built internally so ATK%/HP%/DEF% lookups resolve correctly
    even when multiple shield entries with different scalings are applied
    in the same batch. Returns the updated combined list of all characters'
    active shields (for logging/inspection convenience)."""
    for shieldEntry in shieldEntries:
        target = next((c for c in playerTeam if c.role == shieldEntry.target), None)
        applierChar = next((c for c in playerTeam if c.role == shieldEntry.applier), None)
        if target is None or applierChar is None or shieldEntry.val == 0 or shieldEntry.val == [0, 0]:
            continue
        if not hasattr(target, 'shields') or target.shields is None:
            target.shields = []

        shieldTurn = Turn("", shieldEntry.applier, -1, Targeting.NA, shieldEntry.atkType, [Element.PHYSICAL],
                          [0, 0], [0, 0], 0, shieldEntry.scaling, 0, "ShieldPlaceholder")
        grantedAmount = getShieldGrantedAmount(applierChar, shieldEntry, buffList, shieldTurn)
        if grantedAmount <= 0:
            continue

        existing = next((s for s in target.shields if s.name == shieldEntry.name), None)
        if existing is None:
            newShield = Shield(shieldEntry.name, shieldEntry.val, shieldEntry.scaling, shieldEntry.target,
                               shieldEntry.applier, shieldEntry.targeting, shieldEntry.capMultiplier,
                               shieldEntry.isDefining, shieldEntry.turns, shieldEntry.tickDown, shieldEntry.tdType,
                               shieldEntry.atkType)
            newShield.applyAmount(grantedAmount)
            target.shields.append(newShield)
            logger.info(f"    SHIELD - {target.name} gained shield '{shieldEntry.name}': "
                       f"{newShield.currentAmount:.1f} (cap: {newShield.capValue})")
        else:
            # Refresh duration/tdType/tickDown to the latest application (like a buff refresh)
            existing.turns = shieldEntry.turns
            existing.tickDown = shieldEntry.tickDown
            existing.tdType = shieldEntry.tdType
            # isDefining sources recalc the cap; non-defining sources just add, respecting current cap
            existing.isDefining = shieldEntry.isDefining
            if shieldEntry.isDefining:
                existing.capMultiplier = shieldEntry.capMultiplier
            existing.applyAmount(grantedAmount)
            logger.info(f"    SHIELD - {target.name} topped up shield '{shieldEntry.name}': "
                       f"{existing.currentAmount:.1f} (cap: {existing.capValue})")
        if dmgTracker is not None and hasattr(dmgTracker, 'addShieldGranted'):
            dmgTracker.addShieldGranted(grantedAmount)
    return [s for c in playerTeam for s in (c.shields if hasattr(c, 'shields') and c.shields else [])]

def tickShields(char: Character, tdType: str) -> None:
    """Tick down all shields on every relevant character whose tickDown role
    matches char.role for the given tdType ('START' or 'END'), mirroring
    tickBuffs. Expired shields (turns <= 0 after reduction, or PERM never
    expires on its own) are removed. Shields with currentAmount <= 0 are
    also removed regardless of tdType."""
    cmp = TickDown.START if tdType == "START" else TickDown.END
    playerTeam = Character._current_player_team or []
    for character in playerTeam:
        if not hasattr(character, 'shields') or not character.shields:
            continue
        survivors = []
        for shield in character.shields:
            if shield.currentAmount <= 0:
                logging.info(f"        Shield {shield.name} on {character.name} depleted")
                continue
            if shield.tdType == cmp and shield.tickDown == char.role:
                if shield.turns <= 1:
                    logging.info(f"        Shield {shield.name} on {character.name} expired")
                    continue
                shield.reduceTurns()
            survivors.append(shield)
        character.shields = survivors

def absorbShieldDamage(character: Character, dmg: float, dmgTracker: DmgTracker = None) -> float:
    """Drain dmg from character's active shields, largest currentAmount first.
    Returns the leftover damage that should be applied to the character's HP."""
    if not hasattr(character, 'shields') or not character.shields or dmg <= 0:
        return dmg
    remaining = dmg
    # Largest currentAmount first
    character.shields.sort(key=lambda s: s.currentAmount, reverse=True)
    for shield in character.shields:
        if remaining <= 0:
            break
        before = shield.currentAmount
        remaining = shield.absorb(remaining)
        absorbedThisShield = before - shield.currentAmount
        if absorbedThisShield > 0 and dmgTracker is not None and hasattr(dmgTracker, 'addShieldAbsorbed'):
            dmgTracker.addShieldAbsorbed(absorbedThisShield)
            logger.info(f"    SHIELD - {character.name}'s shield '{shield.name}' absorbed "
                       f"{absorbedThisShield:.1f} dmg (remaining: {shield.currentAmount:.1f})")
    # Remove any shields that were fully depleted by this hit
    character.shields = [s for s in character.shields if s.currentAmount > 0]
    return remaining

def getCharShieldHP(character: Character) -> float:
    """Total current shield HP across all active shields on a character."""
    if not hasattr(character, 'shields') or not character.shields:
        return 0.0
    return sum(s.currentAmount for s in character.shields)

def getEnemySPD(enemy: Enemy, debuffList: list[Debuff]) -> float:
    baseSPD = enemy.spd
    debuffSum = 0
    for debuff in debuffList:
        if (debuff.debuffType == StatTypes.SPD_PERCENT) and (debuff.target == enemy.enemyID):
            debuffSum += debuff.getDebuffVal()
    return baseSPD * (1 - debuffSum)

def initCharAV(char: Character, buffList: list[Buff]):
    charSPD = getCharSPD(char, buffList)
    char.reduceAV(char.currAV - (10000 / charSPD))
    char.currSPD = charSPD

def resetUnitAV(unit, buffList: list[Buff], debuffList: list[Debuff]):
    # check if unit is a char or enemy
    if unit.isChar() and not unit.isSummon(): # Character, check buffList for spd buffs
        initCharAV(unit, buffList)
    elif unit.isChar() and unit.isSummon():
        unit.currAV = 10000 / unit.currSPD
    else: # Enemy, check debuffList for spd debuffs
        eSPD = getEnemySPD(unit, debuffList)
        unit.currAV = 10000 / eSPD
        unit.currSPD = eSPD

def spdAdjustment(teamList: list[Character], buffList: list[Buff]):
    for char in teamList:
        newSPD = getCharSPD(char, buffList)
        if newSPD != char.currSPD:
            char.reduceAV(char.currAV - (char.currAV * char.currSPD / newSPD))
            char.currSPD = newSPD
            logger.info(f"SPD    > {char.name} speed changed to {newSPD:.3f} | NewAV: {char.currAV:.3f}")
    return

def enemySPDAdjustment(enemyTeam: list[Enemy], debuffList: list[Debuff]):
    for enemy in enemyTeam:
        newSPD = getEnemySPD(enemy, debuffList)
        if newSPD != enemy.currSPD:
            enemy.currAV = enemy.currAV * enemy.currSPD / newSPD
        enemy.currSPD = newSPD
    return

def avAdjustment(teamList: list[Character], advList: list[Advance]):
    for adv in advList:
        char = findCharRole(teamList, adv.targetRole)
        # a unit can refuse advances (Robin - Summeretto while Fever is active: she has no place on the action bar). Checked here, not in
        # reduceAV(): spdAdjustment() / initCharAV() also go through reduceAV() and must keep working for her.
        canBeAdvanced = getattr(char, "canBeAdvanced", None)
        if callable(canBeAdvanced) and not canBeAdvanced():
            logger.info(f"ADV    > {char.name} cannot be advanced right now | {adv.name} ({adv.advPercent * 100:.3f}%) has no effect | AV: {char.currAV:.3f}")
            continue
        avRed = (10000 / char.currSPD)  * adv.advPercent
        char.reduceAV(avRed)
        char.priority = char.priority + 15
        logger.info(f"ADV    > {char.name} advanced by {adv.advPercent * 100:.3f}% from {adv.name} | NewAV: {char.currAV:.3f} | Priority: {char.priority}")
    return

def splitHeldAdvances(teamList: list, advList: list[Advance]) -> tuple[list[Advance], list[Advance]]:
    """Splits advList into (ready, held).

    An advance aimed at a unit that is in the middle of its own turn and has set `holdAdvance` (Ellen) is held back: the AV reset at the end of
    that turn would overwrite it. Held advances stay in advList until the main loop has reset the unit's AV; the avAdjustment() right after
    that reset then applies them, so the advance counts for the unit's NEXT turn."""
    ready, held = [], []
    for adv in advList:
        target = findCharRole(teamList, adv.targetRole)
        (held if getattr(target, "holdAdvance", False) else ready).append(adv)
    return ready, held

def sortUnits(allUnits: list) -> list:
    return sorted(allUnits, key=lambda x: (x.currAV, -x.priority))

def setPriority(allUnits: list):
    for i in range(len(allUnits)):
        allUnits[i].priority = len(allUnits) - i

def delayAdjustment(enemyTeam: list[Enemy], delayList: list[Delay], debuffList: list[Debuff]) -> list[Delay]:
    def findEnemy(enemyID: int) -> Enemy:
        return next((currEnemy for currEnemy in enemyTeam if currEnemy.enemyID == enemyID), None)

    res = []
    for delay in delayList:
        enemy = findEnemy(delay.target)
        enemyAV = 10000 / getEnemySPD(enemy, debuffList)
        if not delay.reqBroken or (delay.reqBroken and enemy.broken):
            avRed = enemyAV * delay.delayPercent * -1
            enemy.reduceAV(avRed)
            logger.info(f"DELAY  > {enemy.name} delayed by {delay.delayPercent * 100:.1f}% from {delay.name} | NewAV: {enemy.currAV:.3f}")
        else:
            res.append(delay) # keep the delay in delayList until it can be applied
    return res


def isTargetable(char) -> bool:
    """A memosprite can only be targeted by enemies while it is on the field."""
    return (not getattr(char, "isMemosprite", False)) or bool(getattr(char, "MemoActive", False))

def findMemoMaster(playerTeam: list, memosprite):
    """The memomaster character of a memosprite (matched by name), or None."""
    name = getattr(memosprite, "MemoSummonerName", None)
    return next((c for c in playerTeam if c.name == name), None) if name else None

def addMemoChargeFromEnergy(playerTeam: list, sourceChar, amount: float):
    """Energy regenerated by a (non-memosprite, Energy-using) ally also fills the Charge of every active memosprite that has
    one (Mem: +1% per 10 Energy). Hit energy and Turn energy are handled elsewhere; this covers kill energy and ERR buffs."""
    if amount <= 0 or getattr(sourceChar, "isMemosprite", False) or getattr(sourceChar, "specialEnergy", False):
        return
    for m in playerTeam:
        if getattr(m, "isMemosprite", False) and getattr(m, "MemoActive", False) and hasattr(m, "addCharge"):
            m.addCharge(amount / 10)

def giveEnergy(char, amount: float, playerTeam: list):
    """Give Energy to a unit. A memosprite has no Energy bar: what it would gain goes to its memomaster instead."""
    if getattr(char, "isMemosprite", False):
        master = findMemoMaster(playerTeam, char)
        if master is None:
            return
        master.addEnergy(amount)
        addMemoChargeFromEnergy(playerTeam, master, amount)
        return
    char.addEnergy(amount)
    addMemoChargeFromEnergy(playerTeam, char, amount)

# noinspection PyUnresolvedReferences
def addEnergy(playerTeam: list[Character], enemyTeam: list[Enemy], numAttacks: int,
              attackTypeRatio: list[float], buffList: list[Buff]):
    """Compute and apply energy from enemy attacks.

    Returns (energyPerAttack, hitMap) where:
      - energyPerAttack: list[float] — energy per single attack for each character
        (used for the log line in Combat_Simulator)
      - hitMap: list[tuple[int, float]] — (charIdx, energyGiven) for every individual
        hit across all enemies and all attacks. handleEnemyAttacks reuses this so that
        damage lands on exactly the same characters that received energy.
    """
    aggroLst = [char.aggro if isTargetable(char) else 0 for char in playerTeam]   # off-field memosprites cannot be targeted
    actAttacks = 1 if numAttacks == 0 else numAttacks
    aggroSum = sum(aggroLst)
    finalEnergy = [0.0] * len(playerTeam)
    # hitMap stores (charIdx, energyForThisHit) for every individual attack across
    # all enemies so handleEnemyAttacks can mirror the exact same hits.
    hitMap: list[tuple[int, float]] = []

    for enemy in enemyTeam:
        AggroNumber = randrange(1, aggroSum + 1, 1)
        Number_Keeper = 0
        n = len(playerTeam)

        # Resolve aggro target index
        mainIdx = 0
        cumulative = 0
        for a, aggro in enumerate(aggroLst):
            cumulative += aggro
            if AggroNumber <= cumulative:
                mainIdx = a
                break

        if enemy.enemyType == EnemyType.ADD:
            # Always single target
            for attack in range(actAttacks):
                energyGiven = 10.0 / len(enemyTeam)
                finalEnergy[mainIdx] += energyGiven
                hitMap.append((mainIdx, energyGiven))

        elif enemy.enemyType == EnemyType.ELITE:
            AttackTypeChooser = randrange(1, 3, 1)
            if AttackTypeChooser == 1:
                # Single target
                for attack in range(actAttacks):
                    energyGiven = 10.0 / len(enemyTeam)
                    finalEnergy[mainIdx] += energyGiven
                    hitMap.append((mainIdx, energyGiven))
            else:
                # Blast — main target + adjacent
                targets = [mainIdx]
                if mainIdx > 0:
                    targets.append(mainIdx - 1)
                if mainIdx < n - 1:
                    targets.append(mainIdx + 1)
                targets = [t for t in targets if isTargetable(playerTeam[t])]
                for attack in range(actAttacks):
                    for idx in targets:
                        energyGiven = 10.0 / len(enemyTeam)
                        finalEnergy[idx] += energyGiven
                        hitMap.append((idx, energyGiven))

        elif enemy.enemyType == EnemyType.BOSS:
            AttackTypeChooser = randrange(1, 3, 1)
            if AttackTypeChooser == 1:
                # Blast — main target + adjacent
                targets = [mainIdx]
                if mainIdx > 0:
                    targets.append(mainIdx - 1)
                if mainIdx < n - 1:
                    targets.append(mainIdx + 1)
                targets = [t for t in targets if isTargetable(playerTeam[t])]
                for attack in range(actAttacks):
                    for idx in targets:
                        energyGiven = 10.0 / len(enemyTeam)
                        finalEnergy[idx] += energyGiven
                        hitMap.append((idx, energyGiven))
            else:
                # AOE — all targets, 5 energy each
                for attack in range(actAttacks):
                    for idx in range(n):
                        if not isTargetable(playerTeam[idx]):
                            continue
                        energyGiven = 5.0 / len(enemyTeam)
                        finalEnergy[idx] += energyGiven
                        hitMap.append((idx, energyGiven))

    bangerBuffs: list[Buff] = []
    totalHitRegen = 0.0   # Energy regenerated by the team from these hits (feeds a memosprite's Charge, e.g. Mem: 1% per 10)
    for i, char in enumerate(playerTeam):
        if getattr(char, "isMemosprite", False):
            # A memosprite has no Energy: the Energy it gets from being hit goes to its memomaster (using her ERR).
            master = findMemoMaster(playerTeam, char)
            if master is not None and numAttacks != 0 and finalEnergy[i] > 0:
                masterTurn = Turn(master.name, master.role, -1, Targeting.NA, [AtkType.SPECIAL], [master.element],
                                  [0, 0], [0, 0], 0, master.scaling, 0, "HitEnergyPlaceholder")
                masterErr = getMulERR(master, enemyTeam[0], buffList, [], masterTurn) if not master.specialEnergy else 0
                master.addEnergy(finalEnergy[i] * masterErr)
                totalHitRegen += finalEnergy[i] * masterErr
            continue
        placeHolderTurn = Turn(char.name, char.role, -1, Targeting.NA, [AtkType.SPECIAL], [char.element],
                               [0, 0], [0, 0], 0, char.scaling, 0, "HitEnergyPlaceholder")
        errMul = getMulERR(char, enemyTeam[0], buffList, [], placeHolderTurn) if not char.specialEnergy else 0
        if numAttacks != 0:
            energyAdded = finalEnergy[i] * errMul
            char.addEnergy(energyAdded)
            totalHitRegen += energyAdded

            # Evanescia talent: gaining Energy simultaneously gains equal Banger
            # (capped at 100 per instance). Hit energy goes through this path.
            if char.name == "Evanescia" and energyAdded > 0:
                bangerGain = min(int(energyAdded/1.5), 100)
                bangerBuffs.append(Buff(
                    f"EvanesciaBangerFromHit_{char.Count}",
                    StatTypes.BANGER,
                    bangerGain,
                    char.role,
                    [AtkType.ALL],
                    char.BangerDuration, 100,
                    char.role,
                    TickDown.END
                ))
                char.Count += 1
                logger.info(f"BANGER > {bangerGain} Banger added to Evanescia from hit energy ({energyAdded:.1f})")

    if totalHitRegen > 0:
        for char in playerTeam:
            if getattr(char, "isMemosprite", False) and getattr(char, "MemoActive", False) and hasattr(char, "addCharge"):
                char.addCharge(totalHitRegen / 10)

    return [e / actAttacks for e in finalEnergy], hitMap, bangerBuffs


def processEnemyHits(playerTeam: list[Character], hitMap: list[tuple[int, float]], enemyID: int) -> list[Debuff]:
    """Call useHit() on characters that were hit and collect debuffs."""
    hit_debuffs: list[Debuff] = []
    hit_characters = set()

    # Collect unique characters that were hit
    for charIdx, _ in hitMap:
        hit_characters.add(charIdx)

    # Call useHit once per hit character
    for charIdx in hit_characters:
        char = playerTeam[charIdx]
        bl, dbl, al, dl, tl, hl, sl = char.useHit(enemyID)
        if dbl:
            hit_debuffs.extend(dbl)
            logger.debug(f"{char.name} useHit produced {len(dbl)} debuffs from enemy {enemyID}")

    return hit_debuffs

def getCharDEF(char: Character, buffList: list[Buff]) -> float:
    """Return character's effective DEF stat including base, relics, and all buffs.
    Uses the same getScalingValues path as damage calculations so it is consistent."""
    return getScalingValues(char, buffList, [AtkType.ALL], Scaling.DEF)


def applyRepellency(char: Character, dmg: float, playerTeam: list[Character], buffList: list[Buff],
                    dmgTracker: DmgTracker = None) -> float:
    """Pearl's Talent: consume Repellency (backed by her persistent, capped
    Certified Banger pool — 1 CB = 200 Repellency, tracked as
    pearl.certifiedBanger, separate from the normal decaying StatTypes.BANGER
    buffs) to block 60% of incoming DMG for any ally target hit by an enemy.

    Unlike a normal Shield, this only ever blocks a fixed PERCENTAGE of a
    given hit (not the whole hit up to capacity) — so it's implemented here
    rather than via the Shield class.

    Any CB consumed this way also yoinks 50% to Evanescia (if she's on the
    team), mirroring handleBangerExpiry's existing "teammate's Banger goes
    away -> Evanescia converts 50%" pattern, but for CB lost to Repellency
    consumption rather than to normal buff expiry.

    Mutates buffList in place (via addBuffs) exactly like
    handleBangerConversions/handleBangerExpiry already do, so callers don't
    need to change anything about how they use their buffList afterward.

    Returns the (possibly reduced) dmg after Repellency blocking.
    """
    pearl = findCharName(playerTeam, "Pearl")
    if not pearl or getattr(pearl, "certifiedBanger", 0) <= 0 or dmg <= 0:
        return dmg

    availableRepellency = pearl.certifiedBanger * pearl.repellencyPerCB
    blocked = min(dmg * pearl.repellencyBlockPct, availableRepellency)
    if blocked <= 0:
        return dmg

    consumedCB = blocked / pearl.repellencyPerCB
    pearl.certifiedBanger -= consumedCB

    if dmgTracker is not None and hasattr(dmgTracker, "addShieldAbsorbed"):
        dmgTracker.addShieldAbsorbed(blocked)

    evanescia = findCharName(playerTeam, "Evanescia")
    if evanescia and consumedCB > 0:
        # Let receiveBangerFromExpiration apply its own conversion rate
        # (0.5 base / 1.0 at Evanescia's E2+) — don't pre-halve consumedCB
        # here, that would double-apply the conversion.
        newBuffs = []
        evanescia.receiveBangerFromExpiration(consumedCB, "PearlRepellency", newBuffs)
        if newBuffs:
            addBuffs(buffList, newBuffs)

    logger.info(f"REPELLENCY > Pearl blocked {blocked:.1f} DMG for {char.name} "
               f"(consumed {consumedCB:.2f} CB, remaining: {pearl.certifiedBanger:.2f})")

    return dmg - blocked

def handleEnemyAttacks(enemy: Enemy, playerTeam: list[Character], hitMap: list[tuple[int, float]],
                       buffList: list[Buff], enemyDebuffs: list[Debuff] = None, dmgTracker: DmgTracker = None) -> tuple[bool, list[str], list[Debuff]]:
    """Deal damage to characters based on the hitMap produced by addEnergy.

    Each entry in hitMap is (charIdx, energyGiven). Damage scales with energyGiven:
        10 energy → 100% ATK hit
         5 energy → 50% ATK hit
    so blast/single hits deal full damage and AOE hits deal half.

    DEF formula: defMul = 1 - charDEF / (charDEF + 200 + 10 * enemyLevel)

    Returns (run_should_stop, death_messages, hit_debuffs).
    """
    if not enemy.CanDoDamage:
        return False, [], []

    if enemyDebuffs is None:
        enemyDebuffs = []

    death_messages = []
    run_stop = False
    hit_debuffs: list[Debuff] = []

    # Track which characters were hit (to call useHit only once per character)
    hit_characters = set()

    # Compute enemy ATK multiplier from ATK_REDUCTION debuffs on this enemy
    atkReduction = sum(
        d.val * d.stacks for d in enemyDebuffs
        if d.debuffType == StatTypes.ATK_REDUCTION and d.target == enemy.enemyID
    )
    atkMul = max(0.0, 1.0 - atkReduction)

    # Compute enemy outgoing DMG multiplier from ENEMY_DMG_REDUCTION debuffs on this enemy
    dmgReduction = sum(
        d.val * d.stacks for d in enemyDebuffs
        if d.debuffType == StatTypes.ENEMY_DMG_REDUCTION and d.target == enemy.enemyID
    )
    enemyDmgMul = max(0.0, 1.0 - dmgReduction)

    for charIdx, energyGiven in hitMap:
        char = playerTeam[charIdx]
        charDEF = getCharDEF(char, buffList)
        charLevel = char.level if hasattr(char, 'level') else 80
        dmg = enemy.calcDamageTo(charDEF, charLevel, energyGiven)
        dmg *= atkMul          # apply enemy ATK reduction
        dmg *= enemyDmgMul     # apply enemy DMG reduction
        dmg *= getMulDMGReduction(char, buffList)

        # Pearl Talent: Repellency blocks 60% of this hit before shields,
        # drawn from her persistent Certified Banger pool.
        dmg = applyRepellency(char, dmg, playerTeam, buffList, dmgTracker)

        # ── Shield absorption: drain active shields (largest first) before HP ──
        dmgAfterShield = absorbShieldDamage(char, dmg, dmgTracker)
        char.ChangeHpValue(-dmgAfterShield)

        atkType = "aoe" if energyGiven < 10.0 else "single/blast"
        shieldAbsorbedThisHit = dmg - dmgAfterShield
        logger.info(
            f"    ENEMY  - {enemy.name} [{atkType}] dealt {dmg:.1f} to {char.name} "
            f"(energy: {energyGiven:.1f}, DEF: {charDEF:.0f}, atkMul: {atkMul:.2f}, dmgMul: {enemyDmgMul:.2f}) "
            f"| Shield Absorbed: {shieldAbsorbedThisHit:.1f} | HP Lost: {dmgAfterShield:.1f} "
            f"| HP: {max(0.0, char.currHP):.0f}/{char.maxHP:.0f} | Shield HP: {char.getTotalShieldHP():.0f}")

        if char.currHP <= 0 and not getattr(char, "isMemosprite", False):   # memosprites disappear instead of dying
            msg = f"CHARACTER DEATH - {char.name} was killed by {enemy.name}! Run stopped."
            logger.critical(msg)
            death_messages.append(msg)
            run_stop = True

        # Track this character was hit
        hit_characters.add(charIdx)

    # Call useHit once per hit character and collect debuffs
    for charIdx in hit_characters:
        char = playerTeam[charIdx]
        bl, dbl, al, dl, tl, hl, sl = char.useHit(enemy.enemyID)
        if dbl:
            hit_debuffs.extend(dbl)
            logger.debug(f"{char.name} useHit produced {len(dbl)} debuffs")

    return run_stop, death_messages, hit_debuffs


def checkInTeam(name: str, team: list[Character]) -> bool:
    for char in team:
        if char.name == name:
            return True
    return False

def hasWeakness(weakness: Element, enemyTeam: list[Enemy]) -> bool:
    return weakness in enemyTeam[0].weakness

def tickDebuffs(enemy: Enemy, debuffList: list[Debuff]) -> list[Debuff]:
    newList = []
    for debuff in debuffList:
        if debuff.target == enemy.enemyID:
            if debuff.turns > 1:
                debuff.reduceTurns()
                newList.append(debuff)
            else:
                logging.info(f"        Debuff {debuff.name} expired")
        else:
            newList.append(debuff)
    return newList


# noinspection PyUnresolvedReferences
def tickBuffs(char: Character, buffList: list[Buff], tdType: str) -> list[Buff]:
    newList = []
    cmp = TickDown.START if tdType == "START" else TickDown.END
    for buff in buffList:
        if char.name == "Robin" and not char.canBeAdv and cmp == TickDown.END:
            return buffList
        if buff.tdType == cmp: # must match tdType to tickdown
            if buff.tickDown == char.role: # must match char role to tickdown
                if buff.turns <= 1:
                    logging.info(f"        Buff {buff.name} expired")
                    continue
                buff.reduceTurns()
        newList.append(buff)
    return newList

def takeDebuffDMG(enemy: Enemy, playerTeam: list[Character], buffList: list[Buff], debuffList: list[Debuff]) -> float:
    dmg = 0
    dotList = [debuff for debuff in debuffList if ((debuff.target == enemy.enemyID) and (debuff.isDot or debuff.debuffType == StatTypes.FREEZE or debuff.debuffType == StatTypes.ENTANGLE))]
    for dot in dotList:
        char = findCharRole(playerTeam, dot.charRole)
        pTurn = Turn(char.name, char.role, enemy.enemyID, Targeting.DOT, ["DOT"], [char.element], [0, 0], [0, 0], 0, char.scaling, 0, "Placeholder")
        if dot.debuffType in {StatTypes.BLEED, StatTypes.BURN, StatTypes.WINDSHEAR, StatTypes.SHOCK}: # normal dot debuff damage
            dotDmg = dot.getDebuffVal() * getMulENEMY(char, enemy, buffList, debuffList, pTurn)
            logger.warning(f"    DEBUFF - {enemy.name} took {dotDmg:.3f} Debuff damage from {dot.name}")
        elif dot.debuffType == StatTypes.FREEZE or dot.name == StatTypes.ENTANGLE: # not dot-type damage from breaks, can't be buffed by dot buffs
            pTurn = Turn(char.name, char.role, enemy.enemyID, Targeting.DEBUFF, [], [char.element], [0, 0], [0, 0], 0, char.scaling, 0, "Placeholder")
            dotDmg = dot.getDebuffVal() * getMulENEMY(char, enemy, buffList, debuffList, pTurn)
            logger.warning(f"    DEBUFF - {enemy.name} took {dotDmg:.3f} Debuff damage from {dot.name}")
        else: # dots applied by char
            baseValue = getBaseValue(char, buffList, pTurn)
            percentMul = dot.dotMul
            dmgMul = getMulDMG(char, enemy, buffList, debuffList, pTurn)
            enemyMul = getMulENEMY(char, enemy, buffList, debuffList, pTurn)
            dotDmg = baseValue * percentMul * dmgMul * enemyMul
            logger.warning(f"    DEBUFF - {enemy.name} took {dotDmg:.3f} Debuff damage from {dot.name}")
        dmg += dotDmg
        if enemy.takeHit(dotDmg):
            killMsg = (f"    KILL   - {char.name} killed {enemy.name} via DoT "
                       f"(overkill: {enemy.overkillDMG:.1f})")
            logger.warning(killMsg)
            killEnergy = KILL_ENERGY.get(enemy.enemyType, 0)
            if killEnergy > 0:
                giveEnergy(char, killEnergy, playerTeam)
                logger.info(f"    ENERGY - {char.name} gained {killEnergy} energy for kill")
            enemy.respawn()
            logger.info(f"    SPAWN  - {enemy.name} respawned at full HP, AV set to 0")
    enemy.addDebuffDMG(dmg)
    return dmg

def findCharRole(playerTeam: list[Character], charRole: Role) -> Character:
    for char in playerTeam:
        if char.role == charRole:
            return char

def findCharName(playerTeam: list, charName: str):
    for char in playerTeam:
        if char.name == charName:
            return char

def findBuffName(lst: list, name: str): # works for both buffs and debuffs
    for entry in lst:
        if entry.name == name:
            return entry

def countDebuffs(enemyID: int, debuffList: list[Debuff]) -> int:
    return len([debuff for debuff in debuffList if (debuff.target == enemyID and debuff.val != 0)])

def inTeam(playerTeam: list[Character], charName) -> bool:
    for char in playerTeam:
        if char.name == charName:
            return True
    return False

def addSummons(playerTeam: list[Character]) -> list:
    summons = []
    ahaAdded = False
    charToTurnName = {
        "Pearl": "AhaPearlGoGo",
        "YaoGuang": "AhaYaoGuangGoGo",
        "ElationMC": "AhaElationMCGoGo",
        "Sparxie": "AhaSparxieGoGo",
        "Evanescia": "AhaEvanesciaGoGo",
        "AventurineWaveflair": "AhaAventurineWaveflairGoGo",
        "SilverWolf999": "AhaSilverWolf999GoGo",
        "AeonAha": "AhaGoGo"
    }
    fixedOrder = ["Pearl", "YaoGuang", "ElationMC", "Sparxie", "Evanescia", "AventurineWaveflair", "SilverWolf999", "AeonAha"]

    for char in playerTeam:
        if char.name == "Topaz":
            summons.append(Numby(char.role, Role.NUMBY))
        elif char.name == "Lingsha":
            summons.append(Fuyuan(char.role, Role.FUYUAN))
        elif char.name == "Firefly":
            summons.append(DeHenshin(char.role, Role.HENSHIN))
        elif char.name == "JingYuan":
            summons.append(LightningLord(char.role, Role.LIGHTNINGLORD))
        elif char.name == "MortenaxBlade":
            summons.append(InfiniteFury(char.role, Role.INFINITEFURY))
        elif char.name == "SummerSongbirds":
            summons.append(char.countdown)   # the Fever countdown (FeverCountdown, defined in Summons.py)
        elif char.name == "DanHengPermansorTerrae":
            souldragon = Souldragon(char.targetRole, Role.SOULDRAGON, char)
            char.souldragon = souldragon
            summons.append(souldragon)
        elif char.name == "Ellen":
            summons.append(Sharkboo(char.role, Role.SHARKBOO))
        elif char.name in charToTurnName:
            if not ahaAdded:
                elationTeam = [(c.role, charToTurnName[c.name]) for c in
                               sorted([c for c in playerTeam if c.path == Path.ELATION and c.name in charToTurnName],
                                      key=lambda c: fixedOrder.index(c.name))]
                ahaSummon = Aha(char.role, Role.AHA, elationTeam)
                summons.append(ahaSummon)
                ahaAdded = True
                for c in playerTeam:
                    if c.name == "AeonAha":
                        c.ahaSummon = ahaSummon
    return summons

def handleAdditions(playerTeam: list, enemyTeam: list[Enemy], buffList: list[Buff], debuffList: list[Debuff], advList: list[Advance], delayList: list[Delay], healingList: list[Healing], shieldList: list[Shield],
                    buffToAdd: list[Buff], DebuffToAdd: list[Debuff], advToAdd: list[Advance], delayToAdd: list[Delay], healingToAdd: list[Healing], shieldToAdd: list[Shield]) -> tuple[list[Buff], list[Debuff], list[Advance], list[Delay], list[Healing], list[Shield]]:
    buffs, debuffs, advs, delays, heals = parseBuffs(buffToAdd, playerTeam), parseDebuffs(DebuffToAdd, enemyTeam, defaultEnemyID=enemyTeam[0].enemyID if enemyTeam else 0), parseAdvance(advToAdd, playerTeam), parseDelay(delayToAdd, enemyTeam), parseHealing(healingToAdd, playerTeam, buffList)
    buffList = addBuffs(buffList, buffs)
    debuffList = addBuffs(debuffList, debuffs)
    advList = addAdvance(advList, advs)
    delayList = addDelay(delayList, delays)
    healingList = addHealing(healingList, heals)

    if shieldToAdd:
        resolvedShields = parseShield(shieldToAdd, playerTeam)
        applyShields(resolvedShields, playerTeam, buffList)
        # "An ally provides a Shield" (Robin - Summeretto reads this): remember that it happened, in which action and who provided it
        shielders = [s.applier for s in resolvedShields if s.val != 0 and s.val != [0, 0]]
        if shielders:
            Character.shieldEventSeq = getattr(Character, "shieldEventSeq", 0) + 1
            Character.shieldEvent = (Character.shieldEventSeq, Character.actionId, shielders)

    shieldList = [s for c in playerTeam for s in (c.shields if hasattr(c, 'shields') and c.shields else [])]

    return buffList, debuffList, advList, delayList, healingList, shieldList

def handleTurn(turn: Turn, playerTeam: list[Character], enemyTeam: list[Enemy], buffList: list[Buff], debuffList: list[Debuff], healingList: list[Healing], manualMode = False) -> tuple[Result, list[Debuff], list[Delay]]:
    char = findCharRole(playerTeam, turn.charRole)
    charERR = getMulERR(char, enemyTeam[0], buffList, debuffList, turn)
    baseValue = getBaseValue(char, buffList, turn)
    anyBroken = []
    turnDmg = 0
    ElationturnDmg = 0
    wbDmg = 0
    Total_HPGain = 0
    Total_HPLoss = 0
    numKills = 0
    Scaling_Multiplier = 0
    OGH_Multiplier = 0
    newDebuff, newDelay = [], []
    # The part of this turn's DMG that is True DMG through a TRUEDAMAGE buff (e.g. Mem's Support): those buffs are modelled as a multiplier on
    # the hit, so the True share of a hit is dmg x (1 - 1/mul). Only tracked when Tribbie / Astra Yao is on the team (their E1 ignores True DMG).
    trueDmg = 0.0
    trackTrue = inTeam(playerTeam, "Tribbie") or inTeam(playerTeam, "AstraYao")

    def trackTrueDMG(dmg: float, currEnemy: Enemy, currTurn: Turn):
        nonlocal trueDmg
        if trackTrue:
            mul = getTRUEDAMAGE(char, currEnemy, buffList, debuffList, currTurn)
            if mul > 1.0:
                trueDmg += dmg * (1.0 - 1.0 / mul)

    def processEnemy(currTurn: Turn, currEnemy: Enemy, breakUnits: float, percentMultiplier: float, charCR=0.0, charCD=0.0) -> tuple[list[Debuff], list[Delay]]:
        nonlocal turnDmg, wbDmg, anyBroken, ElationturnDmg, numKills

        charWBE = getMulWBE(char, currEnemy, buffList, debuffList, currTurn)
        charDMG = getMulDMG(char, currEnemy, buffList, debuffList, currTurn)
        charCR =  getMulCR(char, currEnemy, buffList, debuffList, currTurn) if charCR == 0 else charCR
        charCD = getMulCD(char, currEnemy, buffList, debuffList, currTurn) if charCD == 0 else charCD
        enemyMul = getMulENEMY(char, currEnemy, buffList, debuffList, currTurn)
        BangerMUL = getMulBANGER(char, currEnemy, buffList, debuffList, currTurn)
        PunchMUL = getMulPUNCH(char, currEnemy, buffList, debuffList, currTurn)
        MerryMUL = getMulMERRY(char, currEnemy, buffList, debuffList, currTurn)
        enemyBroken = False
        newDebuffs, newDelays = [], []
        # if turn.moveName == "H7UltEnhancedBSC":
        #     print(f"ATK: {baseValue:.3f} | DMG%: {charDMG:.3f} | CR: {charCR:.3f} | CD: {charCD:.3f} | EnemyMul: {enemyMul:.3f}")
        if currTurn.atkType[0] in (AtkType.ELABANGER, AtkType.ELAPUNCH):
            effectiveBase = getScalingValues(char, buffList, currTurn.atkType, Scaling.ELA)
        else:
            effectiveBase = baseValue

        if currTurn.moveName in ("PearlDPSELABasic", "PearlDPSE6ELABasic"):
            pearl = findCharName(playerTeam, "Pearl")
            if pearl is not None:
                pearlBangerMul = getMulBANGER(pearl, currEnemy, buffList, debuffList, currTurn)
                charBangerMul = getMulBANGER(char, currEnemy, buffList, debuffList, currTurn)
                if charBangerMul != 0:
                    BangerMUL *= pearlBangerMul / charBangerMul

                pearlShredMul = getMulSHRED(pearl, currEnemy, buffList, debuffList, currTurn)
                charShredMul = getMulSHRED(char, currEnemy, buffList, debuffList, currTurn)
                if charShredMul != 0:
                    enemyMul *= pearlShredMul / charShredMul

        elif currTurn.moveName in ("YaoGuangTalentADD", "YaoGuangTalentADDSP"):
            yaoGuang = findCharName(playerTeam, "YaoGuang")
            if yaoGuang is not None:
                yaoGuangBangerMul = getMulBANGER(yaoGuang, currEnemy, buffList, debuffList, currTurn)
                charBangerMul = getMulBANGER(char, currEnemy, buffList, debuffList, currTurn)
                if charBangerMul != 0:
                    BangerMUL *= yaoGuangBangerMul / charBangerMul

                yaoGuangELA = getScalingValues(yaoGuang, buffList, currTurn.atkType, Scaling.ELA)
                charELA = getScalingValues(char, buffList, currTurn.atkType, Scaling.ELA)
                if charELA < yaoGuangELA:
                    effectiveBase = yaoGuangELA


        #if currTurn.atkType[0] == AtkType.ELABANGER: #(Ela Damage Debugger)
        #    print(f"ELA DEBUG | effectiveBase: {effectiveBase:.3f} | percentMul: {percentMultiplier:.3f} | PunchMUL: {PunchMUL:.3f} | MerryMUL: {MerryMUL:.3f} | enemyMul: {enemyMul:.3f} | CR: {charCR:.3f} | CD: {charCD:.3f}")

        if currTurn.atkType[0] == AtkType.ELABANGER:
            hitDmg = expectedDMG(
                7535.107 * (1 + effectiveBase) * percentMultiplier * BangerMUL * MerryMUL * enemyMul, charCR, charCD)
            ElationturnDmg += hitDmg
        elif currTurn.atkType[0] == AtkType.ELAPUNCH:
            hitDmg = expectedDMG(
                7535.107 * (1 + effectiveBase) * percentMultiplier * PunchMUL * MerryMUL * enemyMul, charCR, charCD)
            ElationturnDmg += hitDmg
        else:
            hitDmg = expectedDMG(effectiveBase * charDMG * percentMultiplier * enemyMul, charCR, charCD)
            turnDmg += hitDmg
        trackTrueDMG(hitDmg, currEnemy, currTurn)

        # Apply damage to enemy HP and handle kill
        if currEnemy.takeHit(hitDmg):
            numKills += 1
            killMsg = (f"    KILL   - {char.name} killed {currEnemy.name} "
                       f"(overkill: {currEnemy.overkillDMG:.1f})")
            logger.warning(killMsg)
            killEnergy = KILL_ENERGY.get(currEnemy.enemyType, 0)
            if killEnergy > 0:
                giveEnergy(char, killEnergy, playerTeam)
                logger.info(f"    ENERGY - {char.name} gained {killEnergy} energy for kill")
            currEnemy.respawn()
            logger.info(f"    SPAWN  - {currEnemy.name} respawned at full HP, AV set to 0")

        gauge = 0
        if checkValidList(currTurn.element, currEnemy.weakness):
            gauge = breakUnits * charWBE
            enemyBroken = currEnemy.redToughness(gauge)
        elif currTurn.omniBreak:
            gauge = breakUnits * charWBE * currTurn.omniBreakMod
            enemyBroken = currEnemy.redToughness(gauge)
        msg = f"    GAUGE  - Enemy {currEnemy.enemyID} toughness reduced by {gauge:.3f}"
        logger.info(msg)
        if manualMode and gauge > 0:
            print(msg)

        if enemyBroken:
            charBE = getMulBE(char, currEnemy, buffList, debuffList, currTurn)
            anyBroken.append(currEnemy)
            ele = currTurn.element[0]
            enemyBreakMul = getMulENEMY(char, currEnemy, buffList, debuffList, Turn(char.name, char.role, currEnemy.enemyID, Targeting.NA, [AtkType.BRK], [char.element], [0, 0], [0, 0], 0, char.scaling, 0, "PlaceholderTurn"))
            brkMul = getMulBrkDMG(char, currEnemy, buffList, debuffList, currTurn)
            wbDmg += eleDct[ele.value] * wbMultiplier * currEnemy.maxToughnessMul * charBE * enemyBreakMul * brkMul
            trackTrueDMG(eleDct[ele.value] * wbMultiplier * currEnemy.maxToughnessMul * charBE * enemyBreakMul * brkMul, currEnemy, currTurn)
            newDelays.extend(wbDelay(ele, charBE, currEnemy))
            newDebuff.append(wbDebuff(ele, char.role, charBE, currEnemy))
        return newDebuffs, newDelays

    def processBreak(currTurn: Turn, currEnemy: Enemy, breakUnits: float, percentMultiplier: float, breakType: str):
        nonlocal turnDmg, wbDmg, anyBroken

        charBE = getMulBE(char, currEnemy, buffList, debuffList, currTurn)
        brkMul = getMulBrkDMG(char, currEnemy, buffList, debuffList, currTurn)
        eleMul = eleDct[char.element.value]
        enemyMul = getMulENEMY(char, currEnemy, buffList, debuffList, currTurn)
        if breakType == "BREAK": # should only appear when enemies are broken
            breakDMG = eleMul * wbMultiplier * currEnemy.maxToughnessMul * charBE * brkMul * percentMultiplier * enemyMul
            turnDmg += breakDMG
            trackTrueDMG(breakDMG, currEnemy, currTurn)
        elif breakType == "SUPER": # superbreak logic
            sbrkMul = getMulSuperBrkDMG(char, currEnemy, buffList, debuffList, currTurn) # should only be affected by HMC A2 trace for now
            charWBE = getMulWBE(char, currEnemy, buffList, debuffList, currTurn)
            tempDmg = wbMultiplier * percentMultiplier * (breakUnits / 10 * charWBE) * brkMul * sbrkMul * charBE * enemyMul
            turnDmg += tempDmg
            trackTrueDMG(tempDmg, currEnemy, currTurn)
            # print(f"{turn.moveName} | WBMUL: {wbMultiplier:.3f} | SBScg: {percentMultiplier} | ToughnessRed: {breakUnits / 10 * charWBE:.3f} | BrkMul: {brkMul:.3f} | SBrkMul: {sbrkMul:.3f} | CharBE: {charBE:.3f} | EnemyMul: {enemyMul:.3f} | DMG: {tempDmg:.3f}" )
        return

    enemiesHit = []
    preHitStatus = [True if e.broken else False for e in enemyTeam]
    if turn.moveName == "AeonAhaELATrueDMG":
        # True DMG: ignores every multiplier. Total = dmgSplit[0] (20%) of the non-True DMG allies
        # dealt this Aha Instant, divided equally among all enemies.
        trueTotal = turn.dmgSplit[0] * getattr(char, "instantNonTrueDMG", 0.0)
        if enemyTeam and trueTotal > 0:
            share = trueTotal / len(enemyTeam)
            for enemy in enemyTeam:
                enemiesHit.append(enemy)
                turnDmg += share
                logger.warning(f"    TRUE   - {char.name} dealt {share:.3f} True DMG to Enemy {enemy.enemyID}")
                if enemy.takeHit(share):
                    numKills += 1
                    logger.warning(f"    KILL   - {char.name} killed {enemy.name} (overkill: {enemy.overkillDMG:.1f})")
                    killEnergy = KILL_ENERGY.get(enemy.enemyType, 0)
                    if killEnergy > 0:
                        giveEnergy(char, killEnergy, playerTeam)
                    enemy.respawn()
    elif turn.moveName == "SongbirdsE1TrueDMG":
        # E1 (Stray Bird of Summer): True DMG = dmgSplit[0] x the DMG the Songbirds have recorded, dealt to the highest-HP enemy.
        trueTotal = turn.dmgSplit[0] * getattr(char, "recordedDMG", 0.0)
        if enemyTeam and trueTotal > 0:
            enemy = max(enemyTeam, key=lambda e: e.currHP)
            enemiesHit.append(enemy)
            turnDmg += trueTotal
            logger.warning(f"    TRUE   - {char.name} dealt {trueTotal:.3f} True DMG to Enemy {enemy.enemyID}")
            if enemy.takeHit(trueTotal):
                numKills += 1
                logger.warning(f"    KILL   - {char.name} killed {enemy.name} (overkill: {enemy.overkillDMG:.1f})")
                killEnergy = KILL_ENERGY.get(enemy.enemyType, 0)
                if killEnergy > 0:
                    giveEnergy(char, killEnergy, playerTeam)
                enemy.respawn()
    elif turn.moveName in ("TribbieE1TrueDMG", "AstraYaoE1TrueDMG"):
        # E1 of Tribbie / Astra Yao: dmgSplit[0] IS the True DMG (24% of the ally DMG that was just dealt, worked out by the character, ignores
        # every multiplier). It hits turn.targetID = the highest-HP enemy that DMG hit (highest HP now if no target is given).
        trueTotal = turn.dmgSplit[0]
        if enemyTeam and trueTotal > 0:
            enemy = enemyTeam[turn.targetID] if turn.targetID != -1 else max(enemyTeam, key=lambda e: e.currHP)
            enemiesHit.append(enemy)
            turnDmg += trueTotal
            logger.warning(f"    TRUE   - {char.name} dealt {trueTotal:.3f} True DMG to Enemy {enemy.enemyID}")
            if enemy.takeHit(trueTotal):
                numKills += 1
                logger.warning(f"    KILL   - {char.name} killed {enemy.name} (overkill: {enemy.overkillDMG:.1f})")
                killEnergy = KILL_ENERGY.get(enemy.enemyType, 0)
                if killEnergy > 0:
                    giveEnergy(char, killEnergy, playerTeam)
                enemy.respawn()
    elif "BREAK" in turn.targeting.value:
        if "SBREAK" in turn.targeting.value: # superbreak logic
            if turn.targeting == Targeting.AOESB:
                for enemy in enemyTeam:
                    if enemy.broken: # only can apply when enemy is weakness broken
                        enemiesHit.append(enemy)
                        processBreak(turn, enemy, turn.brkSplit[0], turn.dmgSplit[0], "SUPER")
            else:
                enemy = findBestEnemy(char, enemyTeam, buffList, debuffList, turn) if turn.targetID == -1 else enemyTeam[turn.targetID]
                if enemy.broken:
                    enemiesHit.append(enemy)
                    processBreak(turn, enemy, turn.brkSplit[0], turn.dmgSplit[0], "SUPER")
                if enemy.hasAdj and (turn.brkSplit[1] > 0 or turn.dmgSplit[1] > 0):
                    for enemyID in enemy.adjacent:
                        adj_enemy = enemyTeam[enemyID]
                        if adj_enemy.broken:
                            enemiesHit.append(adj_enemy)
                            processBreak(turn, adj_enemy, turn.brkSplit[1], turn.dmgSplit[1], "SUPER")
        else:
            if turn.targeting == Targeting.AOEBREAK: # normal break
                for enemy in enemyTeam:
                    enemiesHit.append(enemy)
                    processBreak(turn, enemy, turn.brkSplit[0], turn.dmgSplit[0], "BREAK")
            else:
                enemy = findBestEnemy(char, enemyTeam, buffList, debuffList, turn) if turn.targetID == -1 else enemyTeam[turn.targetID]
                enemiesHit.append(enemy)
                processBreak(turn, enemy, turn.brkSplit[0], turn.dmgSplit[0], "BREAK")
                if enemy.hasAdj and (turn.brkSplit[1] > 0 or (turn.dmgSplit[1] > 0)):
                    for enemyID in enemy.adjacent:
                        adj_enemy = enemyTeam[enemyID]
                        enemiesHit.append(adj_enemy)
                        processBreak(turn, adj_enemy, turn.brkSplit[1], turn.dmgSplit[1], "BREAK")
    elif turn.targeting == Targeting.AOE:
        # AOE Attack
        for enemy in enemyTeam:
            enemiesHit.append(enemy)
            a, b = processEnemy(turn, enemy, turn.brkSplit[0], turn.dmgSplit[0])
            newDebuff.extend(a)
            newDelay.extend(b)
    elif turn.targeting == Targeting.RANDOM:
        # Single hit on a randomly chosen enemy (e.g. Mem's Baddies! Trouble! small hits)
        enemy = enemyTeam[randrange(len(enemyTeam))] if turn.targetID == -1 else enemyTeam[turn.targetID]
        enemiesHit.append(enemy)
        a, b = processEnemy(turn, enemy, turn.brkSplit[0], turn.dmgSplit[0])
        newDebuff.extend(a)
        newDelay.extend(b)
    elif turn.targeting == Targeting.SPECIAL:
        enemy = findBestEnemy(char, enemyTeam, buffList, debuffList, turn) if turn.targetID == -1 else  enemyTeam[turn.targetID]
        enemiesHit.append(enemy)
        if turn.moveName == "RobinConcertoDMG":
            _, _ = processEnemy(turn, enemy, turn.brkSplit[0], turn.dmgSplit[0], 1.0, 2.5)
        elif turn.moveName == "RobinMoonlessMidnight":
            _, _ = processEnemy(turn, enemy, turn.brkSplit[0], turn.dmgSplit[0], 1.0, 2.5 + 4.5)
        else:
            _, _ = processEnemy(turn, enemy, turn.brkSplit[0], turn.dmgSplit[0])
    else :
        enemy = findBestEnemy(char, enemyTeam, buffList, debuffList, turn) if turn.targetID == -1 else enemyTeam[turn.targetID]
        enemiesHit.append(enemy)
        a, b = processEnemy(turn, enemy, turn.brkSplit[0], turn.dmgSplit[0])
        newDebuff.extend(a)
        newDelay.extend(b)
        if enemy.hasAdj and (turn.brkSplit[1] > 0 or (turn.dmgSplit[1] > 0)):
            for enemyID in enemy.adjacent:
                adj_enemy = enemyTeam[enemyID]
                enemiesHit.append(adj_enemy)
                a, b = processEnemy(turn, adj_enemy, turn.brkSplit[1], turn.dmgSplit[1])
                newDebuff.extend(a)
                newDelay.extend(b)

    if healingList != []:
        for character in playerTeam:
            if character.name == "Huohuo" and character.eidolon >= 4:
                HuohuoExtraMult = True
            else:
                HuohuoExtraMult = False
            for heal in healingList:
                if character.role == heal.applier:
                    enemy = findBestEnemy(character, enemyTeam, buffList, debuffList, turn) if turn.targetID == -1 else enemyTeam[turn.targetID]
                    OGH_Multiplier = getMulOGH(character,enemy,buffList,debuffList,turn)
                    Scaling_Multiplier = getBaseValue(character, buffList, turn)
        for i in range(len(playerTeam)):
            Heal = healingList[i]
            character = playerTeam[i]
            if Heal.target == character.role:
                if HuohuoExtraMult == True and character.maxHP != character.currHP and (
                        Heal.name == "HuoHuoSkillHealingScaling" or Heal.name == "HuoHuoSkillHealingFlat" or Heal.name == "HuoHuoTalentHealingScaling" or Heal.name == "HuoHuoTalentHealingFlat"):
                    ExtraMult = 1+0.8*((character.maxHP-character.currHP)/character.maxHP)
                else:
                    ExtraMult = 1
                if Heal.scaling != (Scaling.Other or Scaling.MAXHP):
                    if Heal.val[0] > 0:
                        Total_HPGain += Heal.val[0] * Scaling_Multiplier * OGH_Multiplier * ExtraMult
                        character.ChangeHpValue(Heal.val[0] * Scaling_Multiplier * OGH_Multiplier * ExtraMult)
                    elif Heal.val[0] < 0:
                        Total_HPLoss += abs(Heal.val[0]) * Scaling_Multiplier
                        character.ChangeHpValue(Heal.val[0] * Scaling_Multiplier)
                elif Heal.scaling == Scaling.Other:
                    if Heal.val[0] > 0:
                        Total_HPGain += Heal.val[0] * OGH_Multiplier * ExtraMult
                        character.ChangeHpValue(Heal.val[0] * OGH_Multiplier * ExtraMult)
                    elif Heal.val[0] < 0:
                        Total_HPLoss += abs(Heal.val[0])
                        character.ChangeHpValue(Heal.val[0])
                elif Heal.scaling == Scaling.MAXHP:
                    if Heal.val[0] > 0:
                        healAmt = Heal.val[0] * character.maxHP * OGH_Multiplier
                        Total_HPGain += healAmt
                        character.ChangeHpValue(healAmt)
                    elif Heal.val[0] < 0:
                        healAmt = Heal.val[0] * character.maxHP * OGH_Multiplier
                        Total_HPLoss += abs(healAmt)
                        character.ChangeHpValue(healAmt)
            elif Heal.target == Role.ALL:
                if Heal.scaling != (Scaling.Other or Scaling.MAXHP):
                    if Heal.val[0] > 0:
                        Total_HPGain += Heal.val[0] * Scaling_Multiplier * OGH_Multiplier
                        character.ChangeHpValue(Heal.val[0] * Scaling_Multiplier * OGH_Multiplier)
                    elif Heal.val[0] < 0:
                        Total_HPLoss += abs(Heal.val[0]) * Scaling_Multiplier
                        character.ChangeHpValue(Heal.val[0] * Scaling_Multiplier)
                elif Heal.scaling == Scaling.Other:
                    character.ChangeHpValue(Heal.val[0] * OGH_Multiplier)
                    if Heal.val[0] > 0:
                        Total_HPGain += Heal.val[0] * OGH_Multiplier
                        character.ChangeHpValue(Heal.val[0] * OGH_Multiplier)
                    elif Heal.val[0] < 0:
                        Total_HPLoss += abs(Heal.val[0])
                        character.ChangeHpValue(Heal.val[0])
                elif Heal.scaling == Scaling.MAXHP:
                    if Heal.val[0] > 0:
                        healAmt = Heal.val[0] * character.maxHP * OGH_Multiplier
                        Total_HPGain += healAmt
                        character.ChangeHpValue(healAmt)
                    elif Heal.val[0] < 0:
                        healAmt = Heal.val[0] * character.maxHP * OGH_Multiplier
                        Total_HPLoss += abs(healAmt)
                        character.ChangeHpValue(healAmt)

    res = Result(turn.charName, turn.charRole, turn.atkType, turn.element, anyBroken, turnDmg, ElationturnDmg, trueDmg, wbDmg, Total_HPGain, Total_HPLoss, turn.errGain * charERR, turn.moveName, enemiesHit, preHitStatus)
    res.numKills = numKills
    res.TrueDmg = trueDmg      # part of the DMG that is True DMG through TRUEDAMAGE buffs (read by Tribbie's E1)
    # Who provided the healing of this Turn. Healing entries wait in healingList until the next Turn is processed, so Turn.charRole is not
    # necessarily the healer. Read by Robin - Summeretto ("an ally provides healing", Special Guest bonus).
    res.healerRoles = []
    if Total_HPGain > 0:
        for heal in healingList:
            healVal = heal.val[0] if isinstance(heal.val, (list, tuple)) else heal.val
            if healVal and healVal > 0 and heal.applier not in res.healerRoles:
                res.healerRoles.append(heal.applier)
    return res, newDebuff, newDelay


def handleEnergyFromBuffs(buffList: list[Buff], debuffList: list[Debuff], playerTeam: list[Character],
                          enemyTeam: list[Enemy]) -> list[Buff]:
    """Handle energy from ERR_T and ERR_F buffs. For Evanescia, also emit a Banger buff
    equal to the energy received (capped at 100 per instance).
    Master Fox fires based on currEnergy crossing multiples of 240 — no separate tracker.
    """
    errBuffs, newList = [], []
    for buff in buffList:
        if buff.buffType == StatTypes.ERR_T or buff.buffType == StatTypes.ERR_F:
            errBuffs.append(buff)
        else:
            newList.append(buff)

    for eb in errBuffs:
        char = findCharRole(playerTeam, eb.target)
        if getattr(char, "isMemosprite", False):
            continue  # a memosprite has no Energy (its Charge is not filled by team-wide Energy buffs aimed at it)
        placeholderTurn = Turn(char.name, char.role, 0, Targeting.NA, [AtkType.SPECIAL], [char.element], [0, 0], [0, 0],
                               0, char.scaling, 0, "PlaceHolderTurn: ERR")
        charERR = getMulERR(char, enemyTeam[0], buffList, debuffList, placeholderTurn) if (
                    (eb.buffType == StatTypes.ERR_T) and not char.specialEnergy) else 1
        errToAdd = eb.getBuffVal() * charERR
        char.addEnergy(errToAdd)
        addMemoChargeFromEnergy(playerTeam, char, errToAdd)

        logger.info(
            f"ERR    > {errToAdd:.3f} energy added to {char.name} from {eb.name} | {char.name} Energy: {char.currEnergy:.3f}")

        # Evanescia talent: gaining Energy also gains equal Banger (capped at 100 per instance)
        if char.name == "Evanescia":
            bangerGain = min(int(errToAdd), 100)
            if hasattr(char, "notePartyTrick"):
                char.notePartyTrick(bangerGain)
            newList.append(Buff(
                f"EvanesciaBangerFromEnergy_{eb.name}",
                StatTypes.BANGER,
                bangerGain,
                char.role,
                [AtkType.ALL],
                1, 1,
                char.role,
                TickDown.END
            ))
            logger.info(f"BANGER > {bangerGain} Banger added to Evanescia from {eb.name}")

    return newList


def handleEvanesciaOwnActionBanger(result: Result, playerTeam: list[Character]) -> list[Buff]:
    """Convert Evanescia's own action energy gains into Banger.

    When Evanescia uses Basic/Skill/Ult/Elation Skill, the energy she gains
    is also converted to an equal amount of Banger.
    """
    banger_buffs = []
    evanescia = findCharName(playerTeam, "Evanescia")

    if not evanescia or result.charRole != evanescia.role:
        return banger_buffs

    # Check if this is an Evanescia action that gives energy
    if result.TotalDamage == 0 and result.errGain > 0:  # Actions that give energy
        energy_to_convert = int(result.errGain)
        if energy_to_convert > 0:
            banger_buff = Buff(
                f"EvanesciaBangerFromAction_{result.turnName}",
                StatTypes.BANGER,
                energy_to_convert,
                evanescia.role,
                [AtkType.ALL],
                1,
                1,
                evanescia.role,
                TickDown.END
            )
            banger_buffs.append(banger_buff)
            logger.info(
                f"BANGER > {energy_to_convert:.1f} Banger added to {evanescia.name} from {result.turnName} energy gain")

    return banger_buffs

def initializeCombatContext(playerTeam: list[Character], enemyTeam: list[Enemy]) -> None:
    """Initialize combat context for all characters at the START of simulation.

    This sets the global references that characters need for:
    - _getEnemyCount() for dynamic Elation mechanics (Evanescia's ult bounces)
    - Banger conversion tracking between Elation characters

    Called from handleSpecialEffects() with checkType="START"
    """
    global _current_combat_enemy_team
    _current_combat_enemy_team = enemyTeam
    Character.set_combat_context(enemyTeam, playerTeam)

    # Register all Elation characters by their participation ID
    for char in playerTeam:
        if hasattr(char, 'path') and char.path == Path.ELATION:
            Character.register_elation_character(char)

    logger.debug(
        f"Combat context initialized: {len(enemyTeam)} enemies, Elation team size: {len([c for c in playerTeam if c.path == Path.ELATION])}")


def handleBangerConversions(buffList: list[Buff], playerTeam: list[Character]) -> list[Buff]:
    """Process Banger conversions for Elation characters.

    When an Elation character with lower participation ID gains Banger,
    Evanescia (if present) converts 50% of it to her own Banger.

    Lower ID = higher priority in the Elation skill order
    Evanescia (ID: 146) has the lowest priority (highest ID)
    """
    evanescia = findCharName(playerTeam, "Evanescia")
    if not evanescia:
        return buffList  # No conversion if Evanescia not in team


    newBuffsToAdd = []

    for buff in buffList:
        # Only process Banger buffs that are NOT for Evanescia herself
        if buff.buffType == StatTypes.BANGER and buff.target != evanescia.role and buff.name != "BangerStartBattle":
            if getattr(buff, 'bangerConverted', False):
                continue

            # Find the character receiving this Banger buff
            source_char = findCharRole(playerTeam, buff.target)

            if buff.name.startswith("TalentBangerFromEnergy_"):
                buff.bangerConverted = True
                continue

            # Check if source is an Elation character with lower ID than Evanescia
            if source_char and hasattr(source_char, 'elationParticipationID'):
                if source_char.elationParticipationID < evanescia.elationParticipationID:
                    convertedAmount = buff.val
                    bl = []
                    evanescia.receiveBangerFromTeammate(int(convertedAmount), source_char.name, bl)
                    newBuffsToAdd.extend(bl)

                    buff.bangerConverted = True

                    logger.info(
                        f"BANGER > {evanescia.name} converted {convertedAmount:.1f} Banger from {source_char.name} (ID {source_char.elationParticipationID})")

    # Add the converted Banger buffs to the buff list
    if newBuffsToAdd:
        buffList = addBuffs(buffList, newBuffsToAdd)

    return buffList

def handleBangerExpiry(buffList: list[Buff], playerTeam: list[Character]) -> list[Buff]:
    """When a teammate's Banger buff is about to expire (turns == 1),
    Evanescia gains 50% of that Banger amount as both Banger and Energy.
    Must be called BEFORE tickBuffs so the expiring buffs are still present.
    """
    evanescia = findCharName(playerTeam, "Evanescia")
    if not evanescia:
        return buffList

    newBuffsToAdd = []

    for buff in buffList:
        # Only process Banger buffs belonging to non-Evanescia teammates
        if (buff.buffType == StatTypes.BANGER
                and buff.target != evanescia.role
                and buff.name != "BangerStartBattle"
                and buff.turns <= 1):

            # Skip if already flagged to avoid double-processing
            if getattr(buff, 'bangerExpired', False):
                continue

            expiryAmount = int(buff.val)
            if expiryAmount <= 0:
                continue

            bl = []
            evanescia.receiveBangerFromExpiration(expiryAmount, buff.name, bl)
            newBuffsToAdd.extend(bl)

            # Mark so this buff isn't processed again if tickBuffs hasn't removed it yet
            buff.bangerExpired = True

            logger.info(
                f"BANGER > {evanescia.name} gained {expiryAmount} Banger+Energy "
                f"from expired buff '{buff.name}' (target: {buff.target})")

    if newBuffsToAdd:
        buffList = addBuffs(buffList, newBuffsToAdd)

    return buffList

def handleCertifiedBangerAccumulation(buffList: list[Buff], playerTeam: list[Character]) -> list[Buff]:
    """Feeds Pearl's persistent, capped certifiedBanger pool from EXTERNAL
    StatTypes.BANGER buffs targeting her role — e.g. Summons.py's Aha
    "BangerELASkill..." buffs. Pearl's OWN sources (equip/useSkl/useUlt/
    the ally-turn-begins Talent trigger) go through her own
    _addCertifiedBanger() directly now and no longer create separate
    scannable buffs, so this only ever sees genuinely external grants.

    Excludes "PearlCertifiedBanger" itself (the single persistent stat
    buff this function's own absorptions ultimately feed, via
    _addCertifiedBanger -> _syncCertifiedBangerBuff) to avoid a
    self-feedback loop.

    REMOVES the original buff from buffList once absorbed — it isn't
    enough to just flag it, since a flag alone doesn't stop it from also
    being summed into Pearl's live Banger stat via the normal
    getCharStat(StatTypes.BANGER, ...) path, on top of the persistent
    stat buff that now also reflects the same value. That was causing a
    genuine double-count (Pearl's live Banger total inflated by whatever
    external buffs hadn't yet naturally expired) rather than the buff
    actually going away once permanently absorbed.

    Evanescia's GAIN-side share for these external buffs is left to the
    existing handleBangerConversions, which runs BEFORE this function in
    MainFunctions' call order — so by the time this removes the buff,
    Evanescia has already had her normal chance to see and convert it.
    Since the buff is removed outright (not just flagged), there's
    nothing left for handleBangerExpiry to later double-dip on either.
    """
    pearl = findCharName(playerTeam, "Pearl")
    if not pearl:
        return buffList

    newList = []
    newBuffsToAdd = []
    for buff in buffList:
        if buff.buffType == StatTypes.BANGER and buff.target == pearl.role and buff.name != "PearlCertifiedBanger":
            localBl = []
            pearl._addCertifiedBanger(buff.val, buff.name, localBl, notifyEvanescia=False)
            newBuffsToAdd.extend(localBl)
            logger.info(f"BANGER > {pearl.name}'s Certified Banger pool +{buff.val:.1f} from '{buff.name}' "
                       f"(now {pearl.certifiedBanger:.2f}/{pearl.certifiedBangerCap:.0f}) — buff removed, absorbed permanently")
            continue  # don't keep the original buff; it's been permanently absorbed
        newList.append(buff)

    if newBuffsToAdd:
        newList = addBuffs(newList, newBuffsToAdd)

    return newList

def handleSPFromBuffs(buffList: list[Buff], spTracker: SpTracker) -> list[Buff]:
    newList = []
    for buff in buffList:
        if buff.buffType == StatTypes.SKLPT:
            spTracker.addSP(buff.getBuffVal() if buff.getBuffVal() > 0 else 0)
            spTracker.redSP(buff.getBuffVal() if buff.getBuffVal() < 0 else 0)
        else:
            newList.append(buff)
    return newList

def handlePunchlineFromBuffs(buffList: list[Buff], playerTeam: list[Character]) -> list[Buff]:
    PunchBuffs, newList = [], []
    for buff in buffList:
        if buff.buffType == StatTypes.PUNCH:
            PunchBuffs.append(buff)
        else:
            newList.append(buff)
    for pb in PunchBuffs:
        char = findCharRole(playerTeam, pb.target)
        PunchToAdd = pb.getBuffVal()
        char.addPunchLine(PunchToAdd)
        logger.info(f"Punch    > {PunchToAdd:.3f} Punchline added to {char.name} from {pb.name} | {char.name} Punchline: {char.Punchline:.3f}")
    return newList

# noinspection DuplicatedCode,PyUnusedLocal
def handleSpec(specStr, unit, playerTeam, summons, enemyTeam, buffList, debuffList, spTracker, typ, manualMode=False):
    gauge = enemyTeam
    specChar = findCharName(playerTeam, specStr)
    placeHolderTurn = Turn(specChar.name, specChar.role, -1, Targeting.NA, [AtkType.SPECIAL], [specChar.element], [0, 0], [0, 0], 0, specChar.scaling, 0, "PH Turn")
    if typ == "START":
        match specStr:
            case "Acheron":
                NihilityCount = sum(1 for c in playerTeam if c.path == Path.NIHILITY and c.role != specChar.role)
                enemyDebuffs = [countDebuffs(e.enemyID, debuffList) for e in enemyTeam]
                return Special(name=specStr, attr1=NihilityCount, attr2=enemyDebuffs, enemies=gauge)

            case "AeonAha":
                SpdList = []
                AHASpdBuffAmount = 0
                i = 0
                DPSName = "AeonAha"
                DPSElement = Element.QUANTUM
                EvanesciaInTeam = False
                for character in playerTeam:
                    if character.path == Path.ELATION:
                        SpdList.append(getCharSPD(character, buffList))
                    if character.role == Role.DPS:
                        DPSName = character.name
                        DPSElement = character.element
                    if character.name == "Evanescia":
                        EvanesciaInTeam = True
                AHASpdList = sorted(SpdList, reverse=True)
                while i < len(AHASpdList):
                    AHASpdBuffAmount += 0.2 * AHASpdList[i] * 0.5 ** (i)
                    i += 1
                TotalElationChar = len(AHASpdList)
                charSPD = getCharSPD(specChar, buffList)
                charBanger = getCharStat(StatTypes.BANGER, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                charELA = getCharStat(StatTypes.ELA, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                return Special(name=specStr, attr1=AHASpdBuffAmount, attr2=TotalElationChar, attr3=DPSName, attr4=charSPD, attr5=DPSElement, attr6=charBanger, attr7=charELA, attr8=EvanesciaInTeam, enemies=gauge)

            case "Archer":
                SPAmount = spTracker.getCurrenSP()
                isOwnTurn = unit.name == "Archer"
                RinTohsakaInTeam = inTeam(playerTeam, "RinTohsaka")
                if RinTohsakaInTeam:
                    RinEidolon = findCharName(playerTeam, "RinTohsaka").eidolon
                else:
                    RinEidolon = 0
                return Special(name=specStr, attr1=SPAmount, attr2=isOwnTurn, attr3=RinTohsakaInTeam, attr4=RinEidolon, enemies=gauge)

            case "Ashveil":
                LowestEnemyHPID = min(enemyTeam, key=lambda e: e.currHP).enemyID

                return Special(name=specStr, attr1=LowestEnemyHPID, enemies=gauge)

            case "AstraYao":
                atk = getScalingValues(specChar, buffList, [AtkType.ALL])
                ignored = sumBuffs([b for b in buffList if b.target == specChar.role and b.buffType == StatTypes.ATK
                                    and b.name in ("RobinDeviatedATK", "AstraYaoSkillATK")])
                return Special(name=specStr, attr1=atk, attr2=atk - ignored, enemies=gauge)

            case "Aventurine":
                avenDef = getBaseValue(specChar, buffList, placeHolderTurn)
                aggroList, _, _ = addEnergy(playerTeam, enemyTeam, 0, atkRatio, buffList)
                bbList = [2 * aggroList[i] if i == specChar.pos else 1 * aggroList[i] for i in range(4)]
                return Special(name=specStr, attr1=avenDef, attr2=sum(bbList), enemies=gauge)

            case "AventurineWaveflair":
                SpdList = []
                AHASpdBuffAmount = 0
                i = 0
                AhaInTeam = False
                AhaEidolon = 0
                for character in playerTeam:
                    if character.path == Path.ELATION:
                        SpdList.append(getCharSPD(character, buffList))
                    if character.name == "AeonAha":
                        AhaInTeam = True
                        AhaEidolon = character.eidolon
                AHASpdList = sorted(SpdList, reverse=True)
                while i < len(AHASpdList):
                    AHASpdBuffAmount += 0.2 * AHASpdList[i] * 0.5 ** (i)
                    i += 1
                TotalElationChar = len(AHASpdList)
                charBanger = getCharStat(StatTypes.BANGER, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                charSPD = getCharSPD(specChar, buffList)
                charELA = getCharStat(StatTypes.ELA, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                return Special(name=specStr, attr1=AHASpdBuffAmount, attr2=TotalElationChar, attr3=charBanger, attr4=charSPD, attr5=AhaInTeam, attr6=AhaEidolon, attr7=charELA, enemies=gauge)

            case "Bronya":
                cd = getCharStat(StatTypes.CD_PERCENT, specChar, enemyTeam[0], buffList, [], placeHolderTurn)
                cd = cd - findBuffName(buffList, "BronyaUltCD").getBuffVal() if "BronyaUltATK" in getBuffNames(buffList) else cd
                return Special(name=specStr, attr1=cd, enemies=gauge)

            case "Cipher":
                CharSPD = getCharSPD(specChar, buffList)
                enemyDebuffs = [countDebuffs(e.enemyID, debuffList) for e in enemyTeam]
                return Special(name=specStr, attr1=CharSPD, attr2=enemyDebuffs, enemies=gauge)

            case "DanHengPermansorTerrae":
                atkStat = getScalingValues(specChar, buffList, [AtkType.ALL])
                return Special(name=specStr, attr1=atkStat, enemies=gauge)

            case "DrRatio":
                enemyDebuffs = [countDebuffs(e.enemyID, debuffList) for e in enemyTeam]
                canUlt = ("RobinFuaCD" in getBuffNames(buffList)) if inTeam(playerTeam, "Robin") else True
                return Special(name=specStr, attr1=enemyDebuffs, attr2=canUlt, enemies=gauge)

            case "ElationMC":
                SpdList = []
                AHASpdBuffAmount = 0
                AhaInTeam = False
                EvanesciaInTeam = False
                AhaEidolon = 0
                i = 0
                for character in playerTeam:
                    if character.path == Path.ELATION:
                        SpdList.append(getCharSPD(character, buffList))
                    if character.name == "AeonAha":
                        AhaInTeam = True
                        AhaEidolon = character.eidolon
                    if character.name == "Evanescia":
                        EvanesciaInTeam = True
                AHASpdList = sorted(SpdList, reverse=True)
                while i < len(AHASpdList):
                    AHASpdBuffAmount += 0.2*AHASpdList[i]*0.5**(i)
                    i += 1
                TotalElationChar = len(AHASpdList)
                atkStat = getScalingValues(specChar, buffList, [AtkType.ALL])
                TotalSPD = getCharSPD(specChar, buffList)
                charBanger = getCharStat(StatTypes.BANGER, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                BangerDict = {char.role: getCharStat(StatTypes.BANGER, char, enemyTeam[0], buffList, debuffList,
                                                  Turn(char.name, char.role, -1, Targeting.NA, [AtkType.ALL],
                                                       [char.element], [0, 0], [0, 0], 0, char.scaling, 0, "PH"))
                           for char in playerTeam}
                targetChar = findCharRole(playerTeam, specChar.targetRole)
                targetHasElaSkill = targetChar.path == Path.ELATION
                elaSkillTurnMap = {
                    "AeonAha": "AhaGoGo",
                    "AventurineWaveflair": "AhaAventurineWaveflairGoGo",
                    "Pearl": "AhaPearlGoGo",
                    "Sparxie": "AhaSparxieGoGo",
                    "YaoGuang": "AhaYaoGuangGoGo",
                    "Evanescia": "AhaEvanesciaGoGo",
                    "SilverWolf999": "AhaSilverWolf999GoGo",
                    "ElationMC": "AhaElationMCGoGo",}
                targetElaSkillTurn = elaSkillTurnMap.get(targetChar.name, "")
                charELA = getCharStat(StatTypes.ELA, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                return Special(name=specStr, attr1=AHASpdBuffAmount, attr2=TotalElationChar, attr3=atkStat, attr4=TotalSPD, attr5=charBanger, attr6=BangerDict, attr7=targetHasElaSkill, attr8=targetElaSkillTurn, attr9=EvanesciaInTeam, attr10=AhaInTeam, attr11=AhaEidolon, attr12=charELA, enemies=gauge)

            case "Ellen":
                # Enemy with the highest current HP -> candidate for Ellen's "Bite Mark" (she keeps the first one she picks)
                HighestEnemyHPID = max(enemyTeam, key=lambda e: e.currHP).enemyID
                buffGivers = set()
                for b in buffList:
                    if b.target != specChar.role or b.val == 0 or b.name.startswith("Ellen"):
                        continue
                    others = [a for a in playerTeam if a.role != specChar.role]
                    giver = next((a for a in others if b.tickDown == a.role), None)
                    if giver is None:
                        named = [a for a in others if b.name.startswith(a.name)]
                        giver = max(named, key=lambda a: len(a.name)) if named else None
                    if giver is not None:
                        buffGivers.add(giver.role)
                return Special(name=specStr, attr1=HighestEnemyHPID, attr2=len(buffGivers), attr3=(getattr(unit, "role", None) == specChar.role), enemies=gauge)

            case "Evanescia":
                SpdList = []
                AHASpdBuffAmount = 0
                AhaInTeam = False
                AhaEidolon = 0
                i = 0
                for character in playerTeam:
                    if character.path == Path.ELATION:
                        SpdList.append(getCharSPD(character, buffList))
                    if character.name == "AeonAha":
                        AhaInTeam = True
                        AhaEidolon = character.eidolon
                AHASpdList = sorted(SpdList, reverse=True)
                while i < len(AHASpdList):
                    AHASpdBuffAmount += 0.2*AHASpdList[i]*0.5**(i)
                    i += 1
                TotalElationChar = len(AHASpdList)
                charELA = getCharStat(StatTypes.ELA, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                charPunch = Character.SharedPunchline
                charBanger = getCharStat(StatTypes.BANGER, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                charCD = getCharStat(StatTypes.CD_PERCENT, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                charERR = getCharStat(StatTypes.ERR_PERCENT, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                return Special(name=specStr, attr1=AHASpdBuffAmount, attr2=TotalElationChar, attr3=charELA, attr4=charPunch, attr5=charBanger, attr6=charCD, attr7=charERR, attr8=AhaInTeam, attr9=AhaEidolon, enemies=gauge)

            case "Feixiao":
                enemyDebuffs = [countDebuffs(e.enemyID, debuffList) for e in enemyTeam]
                feixiaoTurn = True if specChar.name == "Feixiao" else False
                if inTeam(playerTeam, "Robin") and inTeam(playerTeam, "Bronya"):
                    canUlt = ("RobinFuaCD" in getBuffNames(buffList) and "BronyaUltATK" in getBuffNames(buffList))
                elif inTeam(playerTeam, "Robin"):
                    canUlt = "RobinFuaCD" in getBuffNames(buffList)
                elif inTeam(playerTeam, "Bronya"):
                    canUlt = "BronyaUltATK" in getBuffNames(buffList)
                else:
                    canUlt = True
                return Special(name=specStr, attr1=canUlt, attr2=feixiaoTurn, attr3=enemyDebuffs, enemies=gauge)

            case "Firefly":
                res1 = getScalingValues(specChar, buffList, [AtkType.ALL])
                res2 = getCharStat(StatTypes.BE_PERCENT, specChar, enemyTeam[specChar.defaultTarget], buffList, debuffList, placeHolderTurn)
                return Special(name=specStr, attr1=res1, attr2=res2, enemies=gauge)

            case "Fuxuan":
                lst, _, _ = addEnergy(playerTeam, enemyTeam, 0, atkRatio, buffList)
                return Special(name=specStr, attr1=lst, enemies=gauge)

            case "Gallagher":
                beStat = getCharStat(StatTypes.BE_PERCENT, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                canUlt = False if unit.name == "Gallagher" else True
                return Special(name=specStr, attr1=beStat, attr2=canUlt, enemies=gauge)

            case "Gilgamesh":
                SaberInTeam = inTeam(playerTeam, "Saber")
                lst = []
                for char in [char for char in playerTeam if char.name != "Gilgamesh"]:
                    lst.append([0 if char.specialEnergy else char.maxEnergy, char.role])
                CharEnergy = specChar.maxEnergy
                return Special(name=specStr, attr1=SaberInTeam, attr2=lst[0], attr3=lst[1], attr4=lst[2], attr5=CharEnergy, enemies=gauge)

            case "HarmonyMC":
                hmcBE = getCharStat(StatTypes.BE_PERCENT, specChar, enemyTeam[specChar.defaultTarget], buffList, debuffList, placeHolderTurn)
                return Special(name=specStr, attr1=hmcBE, enemies=gauge)

            case "HuntMarch":
                master = findCharRole(playerTeam, findCharName(playerTeam, "HuntMarch").masterRole)
                return Special(name=specStr, attr1=master.element, enemies=gauge)

            case "HuoHuo":
                lst = []
                HPList = []
                for char in [char for char in playerTeam if char.name != "HuoHuo"]:
                    lst.append([0 if char.specialEnergy else char.maxEnergy, char.role])
                for char in playerTeam:
                    HPList.append([getCharMaxHP(char,char.lightcone,buffList), char.role, char.currHP])
                return Special(name=specStr, attr1=lst[0], attr2=lst[1], attr3=lst[2], attr4=HPList[0], attr5=HPList[1], attr6=HPList[2], attr7=HPList[3], enemies=gauge)

            case "HuoHuoOld":
                lst = []
                HPList = []
                for char in [char for char in playerTeam if char.name != "HuoHuo"]:
                    lst.append([0 if char.specialEnergy else char.maxEnergy, char.role])
                for char in playerTeam:
                    HPList.append([getCharMaxHP(char,char.lightcone,buffList), char.role, char.currHP])
                return Special(name=specStr, attr1=lst[0], attr2=lst[1], attr3=lst[2], attr4=HPList[0], attr5=HPList[1], attr6=HPList[2], attr7=HPList[3], enemies=gauge)

            case "Jiaoqiu":
                ashenList = [db.stacks for db in debuffList if db.name == "AshenRoasted"]
                maxStacks = max(ashenList) if len(ashenList) > 0 else 0
                tickField = True if unit.name == "Jiaoqiu" else False
                targetStatus = []
                for enemy in enemyTeam:
                    targetStatus.append("SpringVULN" in getBuffNames([debuff for debuff in debuffList if debuff.target == enemy.enemyID]))
                ehr = getCharStat(StatTypes.EHR_PERCENT, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                return Special(name=specStr, attr1=ehr, attr2=maxStacks, attr3=tickField, attr4=targetStatus, enemies=gauge)

            case "Lingsha":
                fuyuan = findCharName(summons, "Fuyuan")
                canUlt = True if fuyuan.currAV > max([char.currAV for char in playerTeam]) else False
                charBE = getCharStat(StatTypes.BE_PERCENT, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                return Special(name=specStr, attr1=canUlt, enemies=gauge, attr3=charBE)

            case "Mem":
                master = findCharName(playerTeam, specChar.MemoSummonerName)
                masterRole = master.role if master is not None else Role.SUP1
                # only the memomaster's PERMANENT stat buffs are inherited by the memosprite (temporary buffs don't carry over)
                inheritable = (StatTypes.ATK, StatTypes.ATK_PERCENT, StatTypes.DEF, StatTypes.DEF_PERCENT, StatTypes.CR_PERCENT,
                               StatTypes.CD_PERCENT, StatTypes.DMG_PERCENT, StatTypes.BE_PERCENT, StatTypes.WB_EFF,
                               StatTypes.BRK_DMG, StatTypes.ICEPEN)
                RmcBuffs = [b for b in buffList if master is not None and b.target == master.role
                            and b.tdType == TickDown.PERM and b.buffType in inheritable]
                cdStat = getCharStat(StatTypes.CD_PERCENT, specChar, enemyTeam[0], buffList, [], placeHolderTurn)
                # characters without Energy (Mem itself excluded: its "energy" is Charge)
                SpecialEnergyCharacter = [c.name for c in playerTeam if c.specialEnergy and not getattr(c, "isMemosprite", False)]
                targetChar = findCharRole(playerTeam, specChar.MemTarget)
                targetZeroEnergy = targetChar is not None and bool(targetChar.specialEnergy)
                targetMaxEnergy = 0 if (targetChar is None or targetZeroEnergy) else targetChar.maxEnergy
                targetMemoRoles = [c.role for c in playerTeam if getattr(c, "isMemosprite", False) and c is not specChar
                                   and targetChar is not None and getattr(c, "MemoSummonerName", None) == targetChar.name]
                return Special(name=specStr, attr1=RmcBuffs, attr2=masterRole, attr3=cdStat, attr4=targetMaxEnergy,
                               attr5=targetMemoRoles, attr6=SpecialEnergyCharacter, attr7=targetZeroEnergy, attr8=unit.name,
                               enemies=gauge)

            case "MortenaxBlade":
                NihilityCount = 0
                for character in playerTeam:
                    if character.path == Path.NIHILITY:
                        NihilityCount += 1
                charHP = getCharMaxHP(specChar, specChar.lightcone, buffList)
                CharSPD = getCharSPD(specChar, buffList)
                return Special(name=specStr, attr1=NihilityCount, attr2=charHP, attr3=CharSPD, enemies=gauge)

            case "Moze":
                res = ("RobinFuaCD" in getBuffNames(buffList)) if inTeam(playerTeam, "Robin") else True
                return Special(name=specStr, attr1=res, enemies=gauge)

            case "Pearl":
                SpdList = []
                RoleLst = []
                AHASpdBuffAmount = 0
                ElationDPS = False
                DPSName = "Pearl"
                AhaInTeam = False
                AhaEidolon = 0
                i = 0
                for character in playerTeam:
                    if character.path == Path.ELATION:
                        SpdList.append(getCharSPD(character, buffList))
                    if character.path == Path.ELATION and character.role == Role.DPS:
                        ElationDPS = True
                    if character.role == Role.DPS:
                        DPSName = character.name
                    if character.name == "AeonAha":
                        AhaInTeam = True
                        AhaEidolon = character.eidolon
                AHASpdList = sorted(SpdList, reverse=True)
                while i < len(AHASpdList):
                    AHASpdBuffAmount += 0.2 * AHASpdList[i] * 0.5 ** (i)
                    i += 1
                TotalElationChar = len(AHASpdList)
                charELA = getCharStat(StatTypes.ELA, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                charDEF = getScalingValues(specChar, buffList, [AtkType.ALL])
                charBanger = getCharStat(StatTypes.BANGER, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                for char in [char for char in playerTeam if char.name != "Pearl"]:
                    RoleLst.append(char.role)
                logger.debug(f"[PearlELABonus] RoleLst built: {RoleLst} "
                            f"(from playerTeam: {[c.name for c in playerTeam]})")

                yaoguang = findCharName(playerTeam, "YaoGuang")
                yaoguangRole = yaoguang.role if yaoguang is not None else None
                yaoguangEnergyOK = yaoguang is not None and yaoguang.currEnergy >= 90
                dpsRole = Role.DPS

                return Special(name=specStr, attr1=AHASpdBuffAmount, attr2=TotalElationChar, attr3=charELA, attr4=charDEF, attr5=charBanger, attr6=ElationDPS, attr7=DPSName, attr8=RoleLst, attr9=yaoguangRole, attr10=yaoguangEnergyOK, attr11=dpsRole, attr12=AhaInTeam, attr13=AhaEidolon,enemies=gauge)

            case "Rappa":
                atkStat = getScalingValues(specChar, buffList, [AtkType.ALL])
                return Special(name=specStr, attr1=atkStat, enemies=gauge, attr2=inTeam(playerTeam, "RuanMei"))

            case "RinTohsaka":
                SPAmount = spTracker.getCurrenSP()
                ArcherInTeam = inTeam(playerTeam, "Archer")
                CharEnergy = specChar.maxEnergy
                return Special(name=specStr, attr1=SPAmount, attr2=ArcherInTeam, attr3=CharEnergy, enemies=gauge)

            case "Robin":
                atk = getBaseValue(specChar, buffList, placeHolderTurn)
                if "RobinUltBuff" in getBuffNames(buffList):
                    atk -= findBuffName(buffList, "RobinUltBuff").getBuffVal()
                return Special(name=specStr, attr1=atk, enemies=gauge)

            case "RobinSummeretto":
                # Special Guest (marker buff from her Ultimate), her Max HP / ATK and every ally's ATK: Deviated Chords picks ATK or CRIT DMG by comparing them
                guestBuff = next((b for b in buffList if b.name == "RobinSpecialGuest" and b.turns > 0), None)
                allyATK = {}
                for c in playerTeam:
                    if c.name in ("RobinSummeretto", "SummerSongbirds") or getattr(c, "isMemosprite", False):
                        continue
                    ownDeviated = sumBuffs([b for b in buffList if b.name == "RobinDeviatedATK" and b.target == c.role])  # her own buff must not feed the comparison
                    allyATK[c.role] = getCharATK(c, c.lightcone, buffList) - ownDeviated
                return Special(name=specStr, attr1=(guestBuff.target if guestBuff else None), attr2=getCharMaxHP(specChar, specChar.lightcone, buffList),
                               attr3=getCharATK(specChar, specChar.lightcone, buffList), attr4=allyATK, enemies=gauge)

            case "RuanMei":
                be = getCharStat(StatTypes.BE_PERCENT, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                return Special(name=specStr, attr1=be, enemies=gauge)

            case "Saber":
                GilgameshInTeam = inTeam(playerTeam, "Gilgamesh")
                if GilgameshInTeam:
                    GilgameshEidolon = findCharName(playerTeam, "Gilgamesh").eidolon
                else:
                    GilgameshEidolon = 0
                CharEnergy = specChar.maxEnergy
                return Special(name=specStr, attr1=GilgameshEidolon, attr2=CharEnergy, enemies=gauge)

            case "SparkleOld":
                cdStat = getCharStat(StatTypes.CD_PERCENT, specChar, enemyTeam[0], buffList, [], placeHolderTurn)
                if "EarthlyTeamCD" in getBuffNames(buffList):
                    cdStat -= findBuffName(buffList, "EarthlyTeamCD").getBuffVal()
                return Special(name=specStr, attr1=cdStat, enemies=gauge)

            case "Sparkle":
                cdStat = getCharStat(StatTypes.CD_PERCENT, specChar, enemyTeam[0], buffList, [], placeHolderTurn)
                if "EarthlyTeamCD" in getBuffNames(buffList):
                    cdStat -= findBuffName(buffList, "EarthlyTeamCD").getBuffVal()
                currentSP = spTracker.getCurrenSP()
                maxSP = spTracker.maxSP
                return Special(name=specStr, attr1=cdStat, attr2=currentSP, attr3=maxSP, attr4=spTracker, enemies=gauge)

            case "Sparxie":
                SpdList = []
                AHASpdBuffAmount = 0
                i = 0
                AhaInTeam = False
                AhaEidolon = 0
                for character in playerTeam:
                    if character.path == Path.ELATION:
                        SpdList.append(getCharSPD(character,buffList))
                    if character.name == "AeonAha":
                        AhaInTeam = True
                        AhaEidolon = character.eidolon
                AHASpdList = sorted(SpdList, reverse=True)
                while i < len(AHASpdList):
                    AHASpdBuffAmount += 0.2*AHASpdList[i]*0.5**(i)
                    i += 1
                atkStat = getScalingValues(specChar, buffList, [AtkType.ALL])
                SPAmount = spTracker.getCurrenSP()
                TotalElationChar = len(AHASpdList)
                charELA = getCharStat(StatTypes.ELA, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                charBanger = getCharStat(StatTypes.BANGER, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                charPunch = Character.SharedPunchline
                charSPD = getCharSPD(specChar, buffList)
                return Special(name=specStr, attr1=AHASpdBuffAmount, attr2= atkStat, attr3= SPAmount, attr4= TotalElationChar, attr5= charELA, attr6=charBanger, attr7=charPunch, attr8=AhaInTeam, attr9=AhaEidolon, attr10=charSPD, enemies=gauge)

            case "SilverWolf999":
                SpdList = []
                AHASpdBuffAmount = 0
                i = 0
                AhaInTeam = False
                AhaEidolon = 0
                for character in playerTeam:
                    if character.path == Path.ELATION:
                        SpdList.append(getCharSPD(character, buffList))
                    if character.name == "AeonAha":
                        AhaInTeam = True
                        AhaEidolon = character.eidolon
                AHASpdList = sorted(SpdList, reverse=True)
                while i < len(AHASpdList):
                    AHASpdBuffAmount += 0.2*AHASpdList[i]*0.5**(i)
                    i += 1
                TotalElationChar = len(AHASpdList)
                charELA = getCharStat(StatTypes.ELA, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                charPunch = Character.SharedPunchline
                charSPD = getCharSPD(specChar, buffList)
                charBanger = getCharStat(StatTypes.BANGER, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                charCR = getCharStat(StatTypes.CR_PERCENT, specChar, enemyTeam[0], buffList, debuffList,placeHolderTurn)
                return Special(name=specStr, attr1=AHASpdBuffAmount, attr2=TotalElationChar, attr3=charELA, attr4=charPunch, attr5=charSPD, attr6=charBanger, attr7=charCR, attr8=AhaInTeam, attr9=AhaEidolon, enemies=gauge)

            case "SummerSongbirds":
                master = findCharName(playerTeam, specChar.MemoSummonerName)
                inheritable = (StatTypes.CR_PERCENT, StatTypes.CD_PERCENT, StatTypes.DMG_PERCENT, StatTypes.BE_PERCENT,
                               StatTypes.WB_EFF, StatTypes.BRK_DMG, StatTypes.WINPEN)
                masterPerm = [b for b in buffList if master is not None and b.target == master.role and b.tdType == TickDown.PERM]
                permBuffs = [b for b in masterPerm if b.buffType in inheritable]
                # Out-of-combat stats of the memomaster (base + gear + permanent buffs only; temporary combat buffs excluded)
                oocHP, permFlatSPD = 0.0, 0.0
                if master is not None:
                    hpPct = master.getHPPercent() + sumBuffs([b for b in masterPerm if b.buffType == StatTypes.HP_PERCENT])
                    hpFlat = master.getHPFlat() + sumBuffs([b for b in masterPerm if b.buffType == StatTypes.HP])
                    oocHP = (master.baseHP + master.lightcone.baseHP) * (1 + hpPct) + hpFlat
                    permFlatSPD = sumBuffs([b for b in masterPerm if b.buffType == StatTypes.SPD])
                return Special(name=specStr, attr1=permBuffs, attr2=oocHP, attr3=permFlatSPD, enemies=gauge)

            case "Sunday":
                summonRole = next((s.role for s in summons if s.ownerRole == specChar.targetRole and s.name in SummonNames), None)
                energyCap = findCharRole(playerTeam, specChar.targetRole).maxEnergy
                cdStat = getCharStat(StatTypes.CD_PERCENT, specChar, enemyTeam[0], buffList, [], placeHolderTurn)
                sundayTurn = unit.name == "Sunday"
                return Special(name=specStr, attr1=summonRole, attr2=energyCap, attr3=cdStat, attr4=sundayTurn, enemies=gauge)

            case "Sushang":
                HasExtraSwordStance = True if "SushangUltimateAttack" in getBuffNames(buffList) else False
                return Special(name=specStr, attr1=HasExtraSwordStance,attr2=enemyTeam, enemies=gauge)

            case "Topaz":
                fireWeak = hasWeakness(Element.FIRE, enemyTeam)
                canUlt = ("RobinFuaCD" in getBuffNames(buffList)) if inTeam(playerTeam, "Robin") else True
                LowestEnemyHPID = min(enemyTeam, key=lambda e: e.currHP).enemyID if inTeam(playerTeam, "Ashveil") else -1
                return Special(name=specStr, attr1=fireWeak, attr2=canUlt, attr3=LowestEnemyHPID, enemies=gauge)

            case "Tribbie":
                CharacterList = []
                TeamHP = 0
                for character in playerTeam:
                    CharacterList.append(character.name)
                    if character.name != "Tribbie" and character.role != Role.MEMO1 and character.role != Role.MEMO2 and character.role != Role.MEMO3 and character.role != Role.MEMO4:
                        TeamHP = TeamHP + getCharMaxHP(character, character.lightcone, buffList)
                UltIsActive = True if "TribbieUltVuln" in getBuffNames(buffList) else False
                charHP = getCharMaxHP(specChar, specChar.lightcone, buffList)
                return Special(name=specStr, attr1=CharacterList, attr2=TeamHP, attr3= UltIsActive, attr4=charHP, enemies=gauge)

            case "Welt":
                ehr = getCharStat(StatTypes.EHR_PERCENT, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                return Special(name=specStr, attr1=ehr, enemies=gauge)

            case "YaoGuang":
                SpdList = []
                AHASpdBuffAmount = 0
                i = 0
                AhaInTeam = False
                AhaEidolon = 0
                for character in playerTeam:
                    if character.path == Path.ELATION:
                        SpdList.append(getCharSPD(character, buffList))
                    if character.name == "AeonAha":
                        AhaInTeam = True
                        AhaEidolon = character.eidolon
                AHASpdList = sorted(SpdList, reverse=True)
                while i < len(AHASpdList):
                    AHASpdBuffAmount += 0.2*AHASpdList[i]*0.5**(i)
                    i += 1
                TotalElationChar = len(AHASpdList)
                charBanger = getCharStat(StatTypes.BANGER, specChar, enemyTeam[0], buffList, debuffList, placeHolderTurn)
                elaDict = {char.role: getCharStat(StatTypes.ELA, char, enemyTeam[0], buffList, debuffList,
                                                  Turn(char.name, char.role, -1, Targeting.NA, [AtkType.ALL],
                                                       [char.element], [0, 0], [0, 0], 0, char.scaling, 0, "PH"))
                           for char in playerTeam}
                TotalSPD = getCharSPD(specChar, buffList)
                return Special(name=specStr, attr1=AHASpdBuffAmount, attr2=TotalElationChar, attr3=charBanger, attr4=elaDict, attr5=TotalSPD, attr6=AhaInTeam, attr7=AhaEidolon, enemies=gauge)

            case "Yunli":
                yunliSlot = specChar.pos
                lst, _, _ = addEnergy(playerTeam, enemyTeam, 0, atkRatio, buffList)
                return Special(name=specStr, attr1=lst[yunliSlot], enemies=gauge)

            case _:
                return Special(specStr, enemies=gauge)

    elif typ == "END":
        match specStr:
            case "Robin":
                slowestChar = sorted([char for char in playerTeam if char.name != "Robin"], key=lambda x: x.currSPD)[0]
                res = True if slowestChar.name == "Yunli" else unit.role == slowestChar.role
                return Special(name=specStr, attr1=res)

            case "Sunday":
                targetChar = findCharRole(playerTeam, specChar.targetRole)
                targetCRStat = getCharStat(StatTypes.CR_PERCENT, targetChar, enemyTeam[0], buffList, [], placeHolderTurn)
                return Special(name=specStr, attr1=targetCRStat)

            case "Ellen":
                # attr1: Ellen's own turn just ended (E6: Revelry Instant -> extra turn)
                return Special(name=specStr, attr1=(getattr(unit, "role", None) == specChar.role))

            case _:
                return Special(name=specStr)

def wbDelay(ele: Element, charBE: float, enemy: Enemy) -> list[Delay]:
    res = [Delay("STDBreakDelay", 0.25, enemy.enemyID, True, False)]
    breakName = f"{ele.value}-break"
    if ele in [Element.PHYSICAL, Element.WIND, Element.FIRE, Element.LIGHTNING]: # standard break delay
        pass # no additional effects (for now)
    elif ele == Element.ICE:
        res.append(Delay(breakName, 0.50, enemy.enemyID, True, False))
    elif ele == Element.QUANTUM:
        res.append(Delay(breakName, 0.2 * charBE, enemy.enemyID, True, False))
    elif ele == Element.IMAGINARY:
        res.append(Delay(breakName, 0.3 * charBE, enemy.enemyID, True, False))
    return res

def wbDebuff(ele: Element, charRole: Role, charBE: float, enemy: Enemy) -> Debuff:
    debuffName = f"{enemy.name} {ele.value}-break"
    if ele == Element.PHYSICAL:
        return Debuff(debuffName, charRole, StatTypes.BLEED, 2 * wbMultiplier * enemy.maxToughnessMul * charBE, enemy.enemyID, [AtkType.ALL], 2, 1, Targeting.SINGLE,True, [0, 0], False)
    elif ele == Element.FIRE:
        return Debuff(debuffName, charRole, StatTypes.BURN, 1 * wbMultiplier * charBE, enemy.enemyID, [AtkType.ALL], 2, 1, Targeting.SINGLE,True, [0, 0], False)
    elif ele == Element.ICE:
        return Debuff(debuffName, charRole, StatTypes.FREEZE, 1 * wbMultiplier * charBE, enemy.enemyID, [AtkType.ALL], 1, 1, Targeting.SINGLE,False, [0, 0], False)
    elif ele == Element.WIND:
        return Debuff(debuffName, charRole, StatTypes.WINDSHEAR, 3 * wbMultiplier * charBE, enemy.enemyID, [AtkType.ALL], 2, 1, Targeting.SINGLE,True, [0, 0], False)
    elif ele == Element.LIGHTNING:
        return Debuff(debuffName, charRole, StatTypes.SHOCK, 2 * wbMultiplier * charBE, enemy.enemyID, [AtkType.ALL], 2, 1, Targeting.SINGLE,True, [0, 0], False)
    elif ele == Element.QUANTUM:
        return Debuff(debuffName, charRole, StatTypes.ENTANGLE, 1.8 * wbMultiplier * enemy.maxToughnessMul * charBE, enemy.enemyID, [AtkType.ALL], 1, 1, Targeting.SINGLE,False, [0, 0], False)
    elif ele == Element.IMAGINARY:
        return Debuff(debuffName, charRole, StatTypes.SPD_PERCENT, -0.1, enemy.enemyID, [AtkType.ALL], 1, 1, Targeting.SINGLE,False, [0, 0], False)

def findBestEnemy(char: Character, enemyTeam: list[Enemy], buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> Enemy:
    bestEnemy = None
    bestMul = 0
    for enemy in enemyTeam:
        currMul = getMulENEMY(char, enemy, buffList, debuffList, turn)
        if currMul > bestMul:
            bestMul = currMul
            bestEnemy = enemy
    return bestEnemy

def expectedDMG(baseDMG: float, cr: float, cd: float) -> float:
    return (baseDMG * (1 - cr)) + (baseDMG * cr * cd)

# Functions to get various multipliers
def checkValidList(list1: list, list2: list) -> bool:
    if (AtkType.ALL in list2) or (AtkType.ALL in list1) or (Role.ALL in list1) or (Role.ALL in list2):
        return True
    set2 = set(list2)
    return any(l1 in set2 for l1 in list1)

def getBaseValue(char, buffList: list[Buff], turn: Turn) -> float:
    if turn.scaling == Scaling.ATK or turn.scaling == Scaling.DEF or turn.scaling == Scaling.HP or turn.scaling == Scaling.ELA: # normal scaling attacks
        return getScalingValues(char, buffList, turn.atkType)
    else:
        return 0

def getScalingValues(char: Character, buffList: list[Buff], atkType: list[AtkType], scaling: Scaling = None) -> float:
    scaling = scaling if scaling is not None else char.scaling
    base, mul, flat = char.getBaseStat(scaling)
    mulChecker = (StatTypes.ATK_PERCENT if scaling == Scaling.ATK
                  else StatTypes.HP_PERCENT if scaling == Scaling.HP
                  else StatTypes.DEF_PERCENT if scaling == Scaling.DEF
                  else None)
    flatChecker = (StatTypes.ATK if scaling == Scaling.ATK
                   else StatTypes.HP if scaling == Scaling.HP
                   else StatTypes.DEF if scaling == Scaling.DEF
                   else StatTypes.ELA)
    for buff in buffList:
        if buff.target != char.role:
            continue
        if not checkValidList(atkType, buff.atkType):
            continue
        if buff.buffType == mulChecker:
            mul += buff.getBuffVal()
        elif buff.buffType == flatChecker:
            flat += buff.getBuffVal()
    return base * (1 + mul) + flat

def processTurnList(turnList: list[Turn], playerTeam, summons, eTeam, teamBuffs, enemyDebuffs, advList, delayList, healList, shieldList, spTracker, dmgTracker: DmgTracker, manualMode=False):

    while turnList:
        turn = turnList[0]

        spTracker.addSP(turn.spChange if turn.spChange > 0 else 0)
        spTracker.redSP(turn.spChange if turn.spChange < 0 else 0)

        # E2: MortenaxBlade makes all ally ults also count as FUA
        mortenax = next((c for c in playerTeam if c.name == "MortenaxBlade"), None)
        if mortenax and mortenax.eidolon >= 2 and AtkType.ULT in turn.atkType and AtkType.FUA not in turn.atkType:
            turn.atkType.append(AtkType.FUA)

        logging.warning(f"    TURN   - {turn}")
        logging.debug("\n        ----------Char Buffs----------")
        [logging.debug(f"        {buff}") for buff in teamBuffs if (buff.target == turn.charRole and checkValidList(turn.atkType, buff.atkType))]
        logging.debug("        ----------End of Buff List----------")
        logging.debug("        ----------Enemy Debuffs----------")
        [logging.debug(f"        {debuff}") for debuff in enemyDebuffs if debuff.target == turn.targetID]
        logging.debug("        ----------End of Debuff List----------")
        logging.debug("        ----------Healing List----------")
        [logging.debug(f"        {heal}") for heal in healList]
        logging.debug("        ----------End of Healing List----------")
        logging.debug("        ----------Shields List----------")
        [logging.debug(f"        {shield}") for shield in shieldList]
        logging.debug("        ----------End of Shields List----------")


        res, newDebuffs, newDelays = handleTurn(turn, playerTeam, eTeam, teamBuffs, enemyDebuffs, healList,manualMode=manualMode)
        res.debuffsApplied = parseDebuffs(newDebuffs, eTeam, defaultEnemyID=eTeam[0].enemyID if eTeam else 0)
        for character in playerTeam:
            oldMaxHp = character.maxHP
            character.maxHP = getCharMaxHP(character, character.lightcone, teamBuffs)
            character.currHP = character.currHP*(character.maxHP/oldMaxHp)
        healList = []
        dmgTracker.addActionDMG(res.turnDmg)
        dmgTracker.addElationDMG(res.ElationturnDMG)
        dmgTracker.addWeaknessBreakDMG(res.wbDmg)
        dmgTracker.addHPGain(res.HPGain)
        dmgTracker.addHPLoss(res.HPLoss)
        char = findCharRole(playerTeam, res.charRole)
        result = f"RESULT - {res} | {char.name} Energy: {min(char.maxEnergy, char.currEnergy + res.errGain):.0f}/{char.maxEnergy} | SP: {spTracker.getDisp()} | MaxSP: {spTracker.getMaxSP()})"
        logging.warning(f"    {result}")
        if manualMode:
            print(result)
        teamBuffs, enemyDebuffs, advList, delayList, healList, shieldList = handleAdditions(playerTeam, eTeam, teamBuffs, enemyDebuffs, advList, delayList,healList, shieldList, [],newDebuffs, [], newDelays,[], [])

        # For Evanescia specifically: apply her own action's errGain to currEnergy immediately
        # so _tryMasterFoxFUA in ownTurn sees the correct post-action energy.
        # To prevent handleEnergyFromBuffs from double-applying it, remove the matching
        # ERR buff that handleTurn placed into teamBuffs for this turn.
        if res.errGain > 0 and char.name == "Evanescia":
            char.addEnergy(res.errGain)
            # Strip the ERR buff the Turn's errGain produced for Evanescia so it isn't
            # applied a second time by handleEnergyFromBuffs.
            teamBuffs = [b for b in teamBuffs if not (
                b.target == char.role and
                b.buffType in (StatTypes.ERR_T, StatTypes.ERR_F) and
                abs(b.getBuffVal() - res.errGain) < 0.01
            )]

        anyDebuffEmitted = len(newDebuffs) > 0  # from handleTurn (break debuffs)

        for char in playerTeam + summons:
            if hasattr(char, 'lightcone') and hasattr(char.lightcone, 'debuffList'):
                char.lightcone.debuffList = enemyDebuffs
            if char.role == turn.charRole:
                dmgBefore = sum(char.dmgDct.values()) if turn.moveName == "AeonAhaELATrueDMG" else 0.0
                tempB, tempDB, tempA, tempD, newTurns, tempH, tempS = char.ownTurn(turn, res)
                if turn.moveName == "AeonAhaELATrueDMG":
                    missing = res.turnDmg + res.ElationturnDMG - (sum(char.dmgDct.values()) - dmgBefore)
                    if missing > 1e-9:
                        char.dmgDct[AtkType.ELABANGER] = char.dmgDct.get(AtkType.ELABANGER, 0) + missing
            else:
                tempB, tempDB, tempA, tempD, newTurns, tempH, tempS = char.allyTurn(turn, res)
            if len(tempDB) > 0:
                anyDebuffEmitted = True  # this turn caused debuffs (new or refresh)
            teamBuffs, enemyDebuffs, advList, delayList, healList, shieldList = handleAdditions(
                playerTeam, eTeam, teamBuffs, enemyDebuffs, advList, delayList, healList, shieldList,
                tempB, tempDB, tempA, tempD, tempH, tempS)
            turnList.extend(newTurns)

        # Apply advances immediately after all ownTurn/allyTurn callbacks so summons
        # like Numby can act between hits rather than receiving all advances at end of turn
        if advList:
            # advances aimed at a unit that is still in its own turn (holdAdvance) wait for that unit's AV reset, see splitHeldAdvances()
            readyAdv, advList = splitHeldAdvances(playerTeam + summons, advList)
            avAdjustment(playerTeam + summons, readyAdv)
            # If any summon is now ready to act (AV <= 0), stop processing and return
            # control to the main AV loop so the summon can be scheduled immediately.
            # Summons with breakMidTurn=False (e.g. Souldragon) wait until the full
            # turn sequence completes before acting.
            if any(s.currAV <= 0 and getattr(s, 'breakMidTurn', True) for s in summons):
                turnList = turnList[1:]
                break

        # Grant Acheron 1 Slashed Dream if any debuff was emitted this turn
        acheron = next((c for c in playerTeam if c.name == "Acheron"), None)
        if acheron and turn.moveName not in bonusDMG and anyDebuffEmitted and turn.moveName != "AcheronUlt":
            acheron._addSlashedDream(1)
            knotTarget = acheron._knotTarget()
            acheron._addKnot(knotTarget)
            logging.debug(f"Acheron +1 Slashed Dream from debuff ({acheron.currEnergy}/{acheron.maxEnergy})")

        # Flush Cipher's True Damage (tally payouts) into dmgTracker
        cipher = next((c for c in playerTeam if c.name == "Cipher"), None)
        if cipher and cipher.pendingTrueDmg > 0:
            dmgTracker.addActionDMG(cipher.pendingTrueDmg)
            logging.warning(f"    TRUE   - Cipher True DMG flushed to tracker: {cipher.pendingTrueDmg:.1f}")
            cipher.pendingTrueDmg = 0.0

        # Handle Evanescia's own action energy → Banger conversion
        evanescia_banger_from_action = handleEvanesciaOwnActionBanger(res, playerTeam)
        if evanescia_banger_from_action:
            teamBuffs = addBuffs(teamBuffs, evanescia_banger_from_action)

        teamBuffs = handlePunchlineFromBuffs(teamBuffs, playerTeam)

        turnList = turnList[1:]

    return teamBuffs, enemyDebuffs, advList, delayList, turnList, healList, shieldList

def handleUlts(playerTeam, summons, eTeam, teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList, spTracker, dmgTracker, manualMode = False, simAV = 0):

    turnList = []
    # Check if any unit can ult
    for char in playerTeam:
        # For Evanescia: check Master Fox BEFORE the ult consumes energy,
        # so any pending threshold fires first.
        if char.name == "Evanescia" and char.canUseUlt():
            fox_bl, fox_dbl, fox_al, fox_dl, fox_tl, fox_hl, fox_sl = [], [], [], [], [], [], []
            if char._tryMasterFoxFUA(-1, fox_bl, fox_tl):
                teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = handleAdditions(
                    playerTeam, eTeam, teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList,
                    fox_bl, fox_dbl, fox_al, fox_dl, fox_hl, fox_sl)
                turnList.extend(fox_tl)
                teamBuffs, enemyDebuffs, advList, delayList, turnList, healingList, shieldList = processTurnList(
                    turnList, playerTeam, summons, eTeam, teamBuffs, enemyDebuffs, advList,
                    delayList, healingList, shieldList, spTracker, dmgTracker, manualMode=manualMode)
                teamBuffs = handleEnergyFromBuffs(teamBuffs, enemyDebuffs, playerTeam, eTeam)

        if char.canUseUlt() and (char.name != "Cipher" or simAV < 400 or simAV >= 520):
            action, target = "Y", -1
            if manualMode:
                action, target = manualModule(spTracker, playerTeam, summons, eTeam, simAV, char, "ULT")
            if action == "Y":
                ult = f"ULT    > {char.name} used their ultimate"
                logging.critical(ult)
                if manualMode:
                    print(ult)
                Character.actionId += 1   # an Ultimate is its own "action" (see Character.actionId)
                bl, dbl, al, dl, tl, hl, sl = char.useUlt(target)
                teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList = handleAdditions(playerTeam, eTeam, teamBuffs,
                                                                                           enemyDebuffs, advList,
                                                                                           delayList, healingList, shieldList, bl,
                                                                                           dbl, al, dl, hl, sl)
                # E2-style post-ult effect: extend buffs on unit AFTER they've been merged into teamBuffs
                if hasattr(char, 'applyGodmodeBuffExtension'):
                    teamBuffs = char.applyGodmodeBuffExtension(teamBuffs)
                turnList.extend(tl)

        # Handle any new attacks from unit ults
        teamBuffs, enemyDebuffs, advList, delayList, turnList, healingList, shieldList = processTurnList(turnList, playerTeam, summons, eTeam, teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList, spTracker, dmgTracker, manualMode=manualMode)

        # Handle any errGain from unit ults
        teamBuffs = handleEnergyFromBuffs(teamBuffs, enemyDebuffs, playerTeam, eTeam)

        # Add/Minus any SP changes from special effects
        teamBuffs = handleSPFromBuffs(teamBuffs, spTracker)

    return teamBuffs, enemyDebuffs, advList, delayList, healingList, shieldList


def handleSpecialEffects(unit, playerTeam, summons, eTeam, teamBuffs, enemyDebuffs, advList, delayList, healList, shieldList,
                         checkType, spTracker, dmgTracker, manualMode=False):
    turnList = []

    # Initialize combat context on START
    if checkType == "START":
        initializeCombatContext(playerTeam, eTeam)

    # Apply any special effects
    for char in playerTeam:
        spec = char.special()
        specRes = handleSpec(spec, unit, playerTeam, summons, eTeam, teamBuffs, enemyDebuffs, spTracker, checkType,
                             manualMode=manualMode)
        if checkType == "START":
            bl, dbl, al, dl, tl, hl, sl = char.handleSpecialStart(specRes)
        else:
            bl, dbl, al, dl, tl, hl, sl = char.handleSpecialEnd(specRes)
        teamBuffs, enemyDebuffs, advList, delayList, healList, shieldList = handleAdditions(playerTeam, eTeam, teamBuffs,
                                                                                enemyDebuffs, advList, delayList,
                                                                                healList, shieldList, bl, dbl, al, dl, hl, sl)
        turnList.extend(tl)

    # Handle any attacks from special attacks
    teamBuffs, enemyDebuffs, advList, delayList, turnList, healList, shieldList = processTurnList(turnList, playerTeam, summons,
                                                                                      eTeam, teamBuffs, enemyDebuffs,
                                                                                      advList, delayList, healList, shieldList,
                                                                                      spTracker, dmgTracker,
                                                                                      manualMode=manualMode)

    # Add Energy if any was provided from special effects
    teamBuffs = handleEnergyFromBuffs(teamBuffs, enemyDebuffs, playerTeam, eTeam)

    # Add/Minus any SP changes from special effects
    teamBuffs = handleSPFromBuffs(teamBuffs, spTracker)

    # Process Banger expiry for Elation characters (must run before tickBuffs)
    teamBuffs = handleBangerExpiry(teamBuffs, playerTeam)

    # Process Banger conversions for Elation characters
    teamBuffs = handleBangerConversions(teamBuffs, playerTeam)

    # Feed Pearl's persistent Certified Banger/Repellency pool from any
    # Banger buff targeting her role, from any source.
    teamBuffs = handleCertifiedBangerAccumulation(teamBuffs, playerTeam)

    return teamBuffs, enemyDebuffs, advList, delayList, healList, shieldList

def manualModule(spTracker: SpTracker, playerTeam: list[Character], summons: list[Summon], enemyTeam: list[Enemy], simAV: float, unit, actionType) -> tuple[str, int]:
    unit.takeTurn()
    print("===============================================================================================================================================================")
    print(f"INFO   > CURRENT AV: {simAV:.3f} | SP: {spTracker.getDisp()} | MaxSP: {spTracker.getMaxSP()}\n)")
    res1 = "TEAMAV > "
    res2 = "ENERGY > "
    for char in [p for p in (playerTeam + summons)]:
        res1 += f"{char.name}: {char.currAV:.3f} | "
        res2 += f"{char.name}: {char.currEnergy:.0f}/{char.maxEnergy} | "
    print(res1)
    print(res2 + "\n")
    res = "ENEMY  > "
    for enemy in enemyTeam:
        res += f"Enemy {enemy.enemyID} AV: {enemy.currAV:.3f} Toughness: {enemy.gauge:.2f}/{enemy.toughness:.2f} | "
    print(res + "\n")
    output = ""
    userAction = ""
    if actionType == "TURN":
        while userAction.upper() not in {"E", "A", "MEMO"}:
            userAction = input(f"INPUT  > {unit.name} | Energy: {unit.currEnergy:.0f}/{unit.maxEnergy} | Move (E/A/MEMO): ")
            if userAction.upper() not in {"E", "A", "MEMO"}:
                print("Invalid Input!")
                continue
            if userAction.upper() == "E":
                string = "SKILL"
            elif userAction.upper() == "MEMO":
                string = "MEMOATTACK"
            else:
                string = "BASIC"
            output = f"    {unit.name} used {string} against Enemy "
    elif actionType == "ULT":
        while userAction.upper() not in {"Y", "N"}:
            userAction = input(f"INPUT  > {unit.name} Energy: {unit.currEnergy:.0f}/{unit.maxEnergy} | Use Ultimate? (Y/N): ")
            if userAction.upper() not in {"Y", "N"}:
                print("Invalid Input!")
                continue
            if userAction.upper() == "Y":
                output = f"    {unit.name} used their ultimate against Enemy "
            else:
                output = f"    {unit.name} holds their ultimate"
    target = -1
    while target not in range(len(enemyTeam)) and userAction.upper() != "N":
        target = int(input(f"TARGET > Select Enemy Target {[enemy.enemyID for enemy in enemyTeam]}: "))
        if target not in range(len(enemyTeam)):
            print("Invalid Input!")
    if actionType == "ULT" and userAction == "N":
        pass
    else:
        output += str(target)
    print(f"<<< {output}     >>>")
    print("===============================================================================================================================================================")
    return userAction.upper(), target

# Use this function to get the stat of the character, without any associated base multipliers:
# e.g. 1 + dmg%, 1 + err% etc.
def getCharStat(query: StatTypes, char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> float:
    res = 0
    pwrList = [query, penDct[char.element]] if query == StatTypes.PEN else [query]

    res += sum([buff.getBuffVal() for buff in buffList if ((buff.target == char.role) and checkValidList(turn.atkType, buff.atkType) and buff.buffType in pwrList and (not buff.reqBroken or enemy.broken))])
    res += sum([debuff.getDebuffVal() for debuff in debuffList if ((debuff.target == enemy.enemyID) and checkValidList(turn.atkType, debuff.atkType) and debuff.debuffType in pwrList) and checkValidList([char.role], debuff.validFor)])

    match query:
        case StatTypes.BE_PERCENT:
            return res + char.relicStats.getBE() # base multiplier of 1 not added
        case StatTypes.WB_EFF:
            return res # base multiplier of 1 not added
        case StatTypes.EHR_PERCENT:
            return res + char.relicStats.getEHR()
        case StatTypes.ERS_PERCENT:
            return res + char.relicStats.getERS()
        case StatTypes.CR_PERCENT:
            return res + char.relicStats.getCR() # base value of 0.05 added
        case StatTypes.CD_PERCENT:
            return res + char.relicStats.getCD() # base value of 0.5 added, base multi of 1 not added
        case StatTypes.DMG_PERCENT:
            return res + char.relicStats.getDMG() # base value of 1 not added
        case StatTypes.ERR_PERCENT:
            return res + char.relicStats.getERR() # base value of 1 not added
        case StatTypes.OGH_PERCENT:
            return res + char.relicStats.getOGH() # base multiplier of 1 not added
        case StatTypes.SHD_PERCENT:
            return res # base multiplier of 1 not added; pure buff-based (see getMulSHD in the shield-granting path)
        case StatTypes.BRK_DMG:
            return res
        case StatTypes.SBRK_DMG:
            return res
        case StatTypes.SHRED:
            return res
        case StatTypes.PEN:
            return res
        case StatTypes.VULN:
            return res
        case StatTypes.TRUEDAMAGE:
            return res
        case StatTypes.ELA:
            return res
        case StatTypes.BANGER:
            return res
        case StatTypes.PUNCH:
            return res
        case StatTypes.MERRY:
            return res
        case StatTypes.DMG_REDUCTION:
            return res
        case StatTypes.INDEPENDENTDAMAGEMULTIPLIER:
            return res


# Use these functions to directly get the multiplier against the specified enemy for the specified char
def getMulBE(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> float:
    return getCharStat(StatTypes.BE_PERCENT, char, enemy, buffList, debuffList, turn) + 1

def getMulWBE(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> float:
    return getCharStat(StatTypes.WB_EFF, char, enemy, buffList, debuffList, turn) + 1

def getMulEHR(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> float:
    return getCharStat(StatTypes.EHR_PERCENT, char, enemy, buffList, debuffList, turn)

def getMulERS(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> float:
    return getCharStat(StatTypes.ERS_PERCENT, char, enemy, buffList, debuffList, turn)

def getMulCR(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> float:
    return min(1.0, getCharStat(StatTypes.CR_PERCENT, char, enemy, buffList, debuffList, turn))

def getMulCD(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> float:
    return getCharStat(StatTypes.CD_PERCENT, char, enemy, buffList, debuffList, turn) + 1

def getMulDMG(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> float:
    return getCharStat(StatTypes.DMG_PERCENT, char, enemy, buffList, debuffList, turn) + 1

def getMulERR(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> float:
    return getCharStat(StatTypes.ERR_PERCENT, char, enemy, buffList, debuffList, turn) + 1

def getMulOGH(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> float:
    return getCharStat(StatTypes.OGH_PERCENT, char, enemy, buffList, debuffList, turn) + 1

def getMulBrkDMG(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> float:
    return getCharStat(StatTypes.BRK_DMG, char, enemy, buffList, debuffList, turn) + 1

def getMulSuperBrkDMG(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> float:
    return getCharStat(StatTypes.SBRK_DMG, char, enemy, buffList, debuffList, turn) + 1

def getMulSHRED(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> float:
    shred = getCharStat(StatTypes.SHRED, char, enemy, buffList, debuffList, turn)
    return min(1.0, 100 / ((enemy.level + 20) * (1 - shred) + 100))

def getMulVULN(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> float:
    vuln = getCharStat(StatTypes.VULN, char, enemy, buffList, debuffList, turn)
    return min(4.0, 1 + vuln)

def getMulPEN(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> float:
    pen = getCharStat(StatTypes.PEN, char, enemy, buffList, debuffList, turn)
    pen = pen - enemy.getRes(turn.element[0])
    return min(2.0, 1 + pen)

def getTRUEDAMAGE(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff],turn: Turn) -> float:
    return getCharStat(StatTypes.TRUEDAMAGE, char, enemy, buffList, debuffList, turn) + 1

def getMulELA(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff],turn: Turn) -> float:
    return getCharStat(StatTypes.ELA, char, enemy, buffList, debuffList, turn) + 1

def getMulPUNCH(char, enemy, buffList, debuffList, turn):
    return 1 + ((Character.SharedPunchline * 5) / (Character.SharedPunchline + 240))

def getMulBANGER(char, enemy, buffList, debuffList, turn):
    banger = getCharStat(StatTypes.BANGER, char, enemy, buffList, debuffList, turn)
    # Aeon Aha E4: when she deals Elation DMG, an additional 100% of the cumulative Certified
    # Banger stacks possessed by her teammates is taken into account.
    if char.name == "AeonAha" and char.eidolon >= 4 and Character._current_player_team:
        banger += sum(getCharStat(StatTypes.BANGER, c, enemy, buffList, debuffList, turn)
                      for c in Character._current_player_team if c is not char)
    return 1 + banger * 5 / (banger + 240)

def getMulMERRY(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff],turn: Turn) -> float:
    return getCharStat(StatTypes.MERRY, char, enemy, buffList, debuffList, turn) + 1

def getMulDMGReduction(char: Character, buffList: list[Buff]) -> float:
    reduction = getCharStat(StatTypes.DMG_REDUCTION, char, None, buffList, [],
                            Turn(char.name, char.role, -1, Targeting.NA, [AtkType.ALL],
                                 [char.element], [0,0], [0,0], 0, char.scaling, 0, "DMGReductionCheck"))
    return max(0.0, 1.0 - reduction)

def getMulIDM(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff],turn: Turn) -> float:
    return getCharStat(StatTypes.INDEPENDENTDAMAGEMULTIPLIER, char, enemy, buffList, debuffList, turn) + 1

def getMulUNI(enemy: Enemy) -> float:
    return enemy.getUniMul()

def getMulENEMY(char: Character, enemy: Enemy, buffList: list[Buff], debuffList: list[Debuff], turn: Turn) -> float:
    shredMul = getMulSHRED(char, enemy, buffList, debuffList, turn)
    vulnMul = getMulVULN(char, enemy, buffList, debuffList, turn)
    penMul = getMulPEN(char, enemy, buffList, debuffList, turn)
    TrueDamageMul = getTRUEDAMAGE(char, enemy, buffList, debuffList, turn)
    IDMMul = getMulIDM(char, enemy, buffList, debuffList, turn)
    uniMul = getMulUNI(enemy)
    return shredMul * vulnMul * penMul * TrueDamageMul * IDMMul * uniMul