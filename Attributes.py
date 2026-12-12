from enum import Enum, auto

bonusDMG = {"AvenFUAExtras","TYAllyBonus","TYBeneBonus","YunliCullBounce","FeixiaoUlt","RobinConcertoDMG","H7UltEnhancedBSCExtras","H7EnhancedBSCExtras","MozeBonusDMG","RuanMeiBreakBonus","LingshaFuaExtra",
            "RatioE2Bonus","JadeBonusDMG","SamSkillSB","SamSkill","SamBasicSB", "SamBasic","FireflySkillP1","GallagherBasicP1","GallagherEBSCExtras","RuanUltBreak","RuanAllyBreak","HMCSkillExtras","HMCSuperBreak",
            "HMCAllySuperBreak","LingshaAutohealExtra","LingshaE6Extras","RobinMoonlessMidnight","RappaEBASB","RappaEBAP1","RappaBounceHits", "RappaTalentBRK","RappaTalentSBK","JingYuanFuaExtras","SushangSwordStanceExtra"
            ,"SushangSwordStance","HuoHuoAllyERR","MemSkill","TribbieAdditionalDamage","RmcTechnique","SparxieSkillEla","SparxieSkillElaExtra","SparxieUltEla","SparxieElaSkillSmall","SparxieTech","YaoGuangTalentADD",
            "YaoGuangTalentADDSP","YaoGuangELASkillSINGLE","ElationMCTalentSkill","ElationMCELASkillSmall","ElationMCUltTrigger_DPS","EvanesciaMasterFoxELAPUNCH","EvanesciaSkillELAPUNCH","EvanesciaUltELAPUNCH_AOE"
            ,"EvanesciaUltELAPUNCH_ST","EvanesciaTech","SilverWolf999ELASkillExtra","SilverWolf999BigFlippingSword","EvanesciaUltSingle","MortenaxBladeBounceSkill","MortenaxBladeBounceFUA","AshveilTech",
            "AcheronRainblade1","AcheronRainblade2","AcheronRainblade3","AcheronRainbladeKnot1","AcheronRainbladeKnot2","AcheronRainbladeKnot3","AcheronResurgeBounce1","AcheronResurgeBounce2","AcheronResurgeBounce3",
            "AcheronResurgeBounce4","AcheronResurgeBounce5","AcheronResurgeBounce6","AcheronTech","CipherUltST","CipherTech","CipherE4Add","ArcherTech","RinTohsakaUltMain","RinTohsakaSkillSingle","SaberUltSmall",
            "GilgameshUltSingle","GilgameshTechnique","SouldragonBondmateADD","WeltSkillExtra","WeltSlowedAdditionalDMG","WeltAdditionalDMG","WeltE1AdditionalDMG","PearlDPSELABasic","PearlELABasic","PearlELASkillBonusDMG",
            "PearlDPSE6ELABasic","AeonAhaUltExtra","AhaDPSSkill","AeonAhaELATrueDMG","ElationMCUltAscendSmall","AventurineWaveflairSkillELA","AventurineWaveflairUltELA","AventurineWaveflairELASkillRandom",
            "AventurineWaveflairTech","SilverWolf999EnhancedBounce_1","SilverWolf999EnhancedBounce_2","SilverWolf999EnhancedBounce_3","SilverWolf999EnhancedBounce_4","SilverWolf999EnhancedBasicTopLootBox",
            "SongbirdsE1TrueDMG","AstraYaoADDBasic","TribbieE1TrueDMG","AstraYaoE1TrueDMG","EllenUltExtra","EllenIceSeaDivingExtra","EllenTech"} # Will be for special types of damage, and things like additional damage. (Make sure to always update because of Tingyun/Tribbie/Yao Guang/...)
SkillList = {} # Will be used for Cerydra to know which attacks counts as skill and which not
UltimateList = {"BronyaUlt","GallagherUlt","HuoHuoUlt","JiaoqiuUlt","LingshaUlt","LuochaUlt","PelaUlt","RmcUltimate","RuanUltBreak",
                "SparkleUlt","SushangUlt","TingyunUlt","TribbieUlt","SparxieUltReg","YaoGuangUlt","ElationMCUlt", "EvanesciaUlt",
                "SilverWolf999Ult","MortenaxBladeUlt","MortenaxBladeEnhancedUlt","AshveilUlt","AcheronUlt","FeixiaoUltFinal",
                "CipherUltAOE","ArcherUlt","RinTohsakaUltSide","SaberUltBig","GilgameshUltAll","DanHengPermansorTerraeUlt",
                "WeltUlt","PearlUlt","AventurineWaveflairUlt","AeonAhaUlt","RobinSummerettoUlt","EllenUlt"} # Is used for Tribbie to know which attack is Ultimate launch (Make sure to always update)
ElationSkillList = {"ElationMCELASkillBig","EvanesciaELASkill","SilverWolf999ELASkill","SilverWolf999NormalELASkill",
                    "SparxieElaSkillBig","YaoGuangELASkillAOE","PearlELASkill","AeonAhaELASkill","ElationMCUltAscendBig",
                    "AventurineWaveflairELASkill"}
TrueDamageSources = {"AeonAhaELATrueDMG","SongbirdsE1TrueDMG","TribbieE1TrueDMG","AstraYaoE1TrueDMG",}
SummonNames = {"Numby","Fuyuan","LightningLord","Souldragon","Sharkboo"} # Used for Sunday to know which summons he can advance and just keep track of actual summons

wbMultiplier = 3767.5533
eleDct = {"PHY": 2.0, "FIR": 2.0, "WIN": 1.5, "ICE": 1.0, "LNG": 1.0, "QUA": 0.5, "IMG": 0.5}
atkRatio_Elites = [0.5, 0.5, 0]
atkRatio_Bosses = [0, 0.5, 0.5]
atkRatio_Adds = [1, 0, 0]
atkRatio = [0.55, 0.2, 0.25]

class StatTypes(Enum):
    SPD = "SPD"
    HP = "HP"
    ATK = "ATK"
    DEF = "DEF"
    ELA = "Elation"
    SPD_PERCENT = "SPD%"
    HP_PERCENT = "HP%"
    ATK_PERCENT = "ATK%"
    DEF_PERCENT = "DEF%"
    CR_PERCENT = "CR%"
    CD_PERCENT = "CD%"
    BE_PERCENT = "BE%"

    WB_EFF = "WBE%"
    BRK_DMG = "BRK_DMG%"
    SBRK_DMG = "SBRK_DMG%"
    OGH_PERCENT = "OGH%"
    SHD_PERCENT = "SHD%"
    ERR_PERCENT = "ERR%"
    EHR_PERCENT = "EHR%"
    ERS_PERCENT = "ERS%"
    DMG_PERCENT = "DMG%"
    SHRED = "SHRED"
    VULN = "VULN"
    PEN = "PEN"
    ERR_T = "ERR_T"
    ERR_F = "ERR_F"
    SKLPT = "SKILLPOINT"
    DMG_REDUCTION = "DMG_REDUCTION"
    BANGER = "BANGER"
    PUNCH = "PUNCH"
    MERRY = "MERRY"

    ICEPEN = "ICEPEN"
    FIRPEN = "FIRPEN"
    LNGPEN = "LNGPEN"
    WINPEN = "WINPEN"
    PHYPEN = "PHYPEN"
    QUAPEN = "QUAPEN"
    IMGPEN = "IMGPEN"

    ENTANGLE = "ENTANGLE"
    SHOCK = "SHOCK"
    WINDSHEAR = "WINDSHEAR"
    FREEZE = "FREEZE"
    BURN = "BURN"
    BLEED = "BLEED"

    TRUEDAMAGE = "TRUEDAMAGE"
    INDEPENDENTDAMAGEMULTIPLIER = "IDM"

    ATK_REDUCTION = "ATK_REDUCTION"       # reduces enemy ATK stat (debuff on enemy)
    ENEMY_DMG_REDUCTION = "ENEMY_DMG_REDUCTION"  # reduces outgoing damage dealt by enemy (debuff on enemy)

    GENERIC = "Generic" # generic debuff that weakens the enemy, does not buff the characters damage

class Element(Enum):
    WIND = "WIN"
    FIRE = "FIR"
    LIGHTNING = "LNG"
    IMAGINARY = "IMG"
    QUANTUM = "QUA"
    ICE = "ICE"
    PHYSICAL = "PHY"

class Path(Enum):
    HUNT = 1
    ERUDITION = 2
    HARMONY = 3
    NIHILITY = 4
    ABUNDANCE = 5
    REMEMBRANCE = 6
    MEM = 7
    ELATION = 8
    DESTRUCTION = 9
    GARMENTMAKER = 10
    PRESERVATION = 11

class Role(Enum):
    DPS = auto()
    SUBDPS = auto()
    SUP1 = auto()
    SUP2 = auto()
    SUS = auto()
    MEMO1 = auto()
    MEMO2 = auto()
    MEMO3 = auto()
    MEMO4 = auto()
    ALL = auto()
    SELF = auto()
    TEAM = auto()  # everyone except the source of the buff
    ENEMY = auto()
    # Summon roles
    LIGHTNINGLORD = auto()
    NUMBY = auto()
    FUYUAN = auto()
    HENSHIN = auto()
    INFINITEFURY = auto()
    AHA = auto()
    SOULDRAGON = auto()
    FEVERCOUNTDOWN = auto()
    SHARKBOO = auto()
    # Memosprite roles
    Mem = auto()

class Scaling(Enum):
    ATK = "ATK%"
    HP = "HP%"
    DEF = "DEF%"
    ELA = "ELA%"
    MAXHP = "MAXHP%"
    Other = "Other"

class TickDown(Enum):
    END = auto()
    START = auto()
    PERM = auto()

class Targeting(Enum):
    SINGLE = "ST"
    BLAST = "BLAST"
    RANDOM = "RANDOM"
    AOE = "AOE"
    NA = "NA"
    SPECIAL = "SPECIAL"
    STBREAK = "STBREAK"
    BLASTBREAK = "BLASTBREAK"
    AOEBREAK = "AOEBREAK"
    STSB = "STSBREAK"
    BLASTSB = "BLASTSBREAK"
    AOESB = "AOESBREAK"
    DOT = "DOT"
    DEBUFF = "DEBUFF"

class AtkType(Enum):
    BSC = auto()
    SKL = auto()
    ULT = auto()
    FUA = auto()
    BRK = auto()
    SBK = auto()
    DOT = auto()
    MEMO = auto()
    ELABANGER = auto()
    ELAPUNCH = auto()
    ADD = auto()
    ALL = auto()
    TECH = auto()
    SPECIAL = auto() # special attacks, only takes effect from "ALL"-type buffs
    # Special Buffs/AtkTypes
    DUKEFUA = auto()
    DUKEULT = auto()
    TOPAZULT = auto()
    TOPAZFUA = auto()
    UEBSC = auto() # Hunt March
    EBSC = auto() # Hunt March
    ESKILL = auto() # Firefly
    HMCSBK = auto() # bonus superbreak dmg from Hmc
    FUGUESBK = auto() # bonus superbreak dmg from Fugue

class EnemyType(Enum):
    ELITE = auto()
    BOSS = auto()
    ADD = auto()

class Priority(Enum):
    DEFAULT = auto()
    BREAKER = auto()
    BROKEN = auto()
    MIDDLE = auto()

penDct = {Element.PHYSICAL: StatTypes.PHYPEN, Element.FIRE: StatTypes.FIRPEN,Element.WIND: StatTypes.WINPEN,Element.ICE: StatTypes.ICEPEN, Element.QUANTUM: StatTypes.QUAPEN, Element.LIGHTNING: StatTypes.LNGPEN, Element.IMAGINARY: StatTypes.IMGPEN}