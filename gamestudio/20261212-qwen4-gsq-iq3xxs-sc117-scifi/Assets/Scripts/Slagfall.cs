using System;
using System.Collections.Generic;
using UnityEngine;

namespace Slagfall
{
    public enum SlotType { Weapon, Armor, Orb, Consumable, Key }
    public enum QuestStage { NotStarted, CoresNeeded, CoresLoaded, BossDown, Complete }

    public class ItemDef
    {
        public string id;
        public string name;
        public string desc;
        public int price;
        public bool buyable = true;
        public bool sellable = true;
        public bool consumable;
        public SlotType slot;
        public int atk, def, res, hp, mp, spd, luck;
        public string[] grants;
        public int healHp, healMp, revivePct;
        public bool escape;
    }

    public class InvEntry
    {
        public string id;
        public int count;
        public InvEntry(string i, int c) { id = i; count = c; }
    }

    public class OrbDef
    {
        public string id;
        public string name;
        public string desc;
        public string[] grants;
        public int atk, def, res, hp, mp, spd;
    }

    public class AbilityDef
    {
        public string id;
        public string name;
        public string desc;
        public int cost;
        public int power;
        public bool heal;
        public bool aoe;
        public bool guardBreak;
        public bool stun;
    }

    public class HeroDef
    {
        public string id;
        public string name;
        public string title;
        public string blurb;
        public Color primary;
        public Color accent;
        public int baseHp, baseMp, baseAtk, baseDef, baseRes, baseSpd, baseLuck;
        public int hpPerLevel, mpPerLevel, atkPerLevel, defPerLevel, resPerLevel, spdPerLevel;
        public string weapon;
        public string armor;
        public string orbA;
        public string orbB;
    }

    public class EnemyDef
    {
        public string id;
        public string name;
        public Color primary;
        public Color accent;
        public int hp, mp, atk, def, res, spd, xp, credits, scale;
        public string[] skills;
        public bool boss;
    }

    public class HeroState
    {
        public string id;
        public int level;
        public int xp;
        public int hp, mp;
        public string weapon;
        public string armor;
        public string orbA;
        public string orbB;

        public int MaxHp() { var h = Db.Hero(id); if (h == null) return 100; return h.baseHp + (level - 1) * h.hpPerLevel; }
        public int MaxMp() { var h = Db.Hero(id); if (h == null) return 20; return h.baseMp + (level - 1) * h.mpPerLevel; }
        public int BaseAtk() { var h = Db.Hero(id); if (h == null) return 20; return h.baseAtk + (level - 1) * h.atkPerLevel; }
        public int BaseDef() { var h = Db.Hero(id); if (h == null) return 10; return h.baseDef + (level - 1) * h.defPerLevel; }
        public int BaseRes() { var h = Db.Hero(id); if (h == null) return 10; return h.baseRes + (level - 1) * h.resPerLevel; }
        public int BaseSpd() { var h = Db.Hero(id); if (h == null) return 12; return h.baseSpd + (level - 1) * h.spdPerLevel; }

        public int BonusAtk() { return Bonus("atk"); }
        public int BonusDef() { return Bonus("def"); }
        public int BonusHp() { return Bonus("hp"); }
        public int BonusMp() { return Bonus("mp"); }
        public int BonusSpd() { return Bonus("spd"); }
        public int BonusRes() { return Bonus("res"); }

        int Bonus(string stat)
        {
            int v = 0;
            v += SlotBonus(weapon, stat);
            v += SlotBonus(armor, stat);
            v += SlotBonus(orbA, stat);
            v += SlotBonus(orbB, stat);
            return v;
        }

        static int SlotBonus(string id, string stat)
        {
            if (string.IsNullOrEmpty(id)) return 0;
            ItemDef it = Db.Item(id);
            if (it != null) return ItemStat(it, stat);
            OrbDef ob = Db.Orb(id);
            if (ob != null) return OrbStat(ob, stat);
            return 0;
        }

        public static int ItemStat(ItemDef it, string stat)
        {
            if (it == null) return 0;
            switch (stat) { case "atk": return it.atk; case "def": return it.def; case "res": return it.res; case "hp": return it.hp; case "mp": return it.mp; case "spd": return it.spd; case "luck": return it.luck; }
            return 0;
        }

        public static int OrbStat(OrbDef ob, string stat)
        {
            if (ob == null) return 0;
            switch (stat) { case "atk": return ob.atk; case "def": return ob.def; case "res": return ob.res; case "hp": return ob.hp; case "mp": return ob.mp; case "spd": return ob.spd; }
            return 0;
        }
    }

    public static class Db
    {
        public static readonly Dictionary<string, ItemDef> Items = new Dictionary<string, ItemDef>();
        public static readonly Dictionary<string, OrbDef> Orbs = new Dictionary<string, OrbDef>();
        public static readonly Dictionary<string, AbilityDef> Abilities = new Dictionary<string, AbilityDef>();
        public static readonly Dictionary<string, HeroDef> Heroes = new Dictionary<string, HeroDef>();
        public static readonly Dictionary<string, EnemyDef> Enemies = new Dictionary<string, EnemyDef>();
        public static readonly List<string> ShopStock = new List<string>();

        public static ItemDef Item(string id) { ItemDef d; return (!string.IsNullOrEmpty(id) && Items.TryGetValue(id, out d)) ? d : null; }
        public static OrbDef Orb(string id) { OrbDef d; return (!string.IsNullOrEmpty(id) && Orbs.TryGetValue(id, out d)) ? d : null; }
        public static AbilityDef Ability(string id) { AbilityDef d; return (!string.IsNullOrEmpty(id) && Abilities.TryGetValue(id, out d)) ? d : null; }
        public static HeroDef Hero(string id) { HeroDef d; return (!string.IsNullOrEmpty(id) && Heroes.TryGetValue(id, out d)) ? d : null; }
        public static EnemyDef Enemy(string id) { EnemyDef d; return (!string.IsNullOrEmpty(id) && Enemies.TryGetValue(id, out d)) ? d : null; }

        static ItemDef Add(string id, string name, string desc, int price, SlotType slot, int atk, int def, int res, int hp, int mp, int spd, int luck, bool buyable, bool sellable, bool consumable, string[] grants)
        {
            ItemDef d = new ItemDef();
            d.id = id; d.name = name; d.desc = desc; d.price = price; d.slot = slot;
            d.atk = atk; d.def = def; d.res = res; d.hp = hp; d.mp = mp; d.spd = spd; d.luck = luck;
            d.buyable = buyable; d.sellable = sellable; d.consumable = consumable; d.grants = grants;
            Items[id] = d;
            return d;
        }

        static void Orb(string id, string name, string desc, string[] grants, int atk, int def, int res, int hp, int mp, int spd)
        {
            OrbDef d = new OrbDef();
            d.id = id; d.name = name; d.desc = desc; d.grants = grants; d.atk = atk; d.def = def; d.res = res; d.hp = hp; d.mp = mp; d.spd = spd;
            Orbs[id] = d;
        }

        static void Ab(string id, string name, string desc, int cost, int power, bool heal, bool aoe, bool guardBreak, bool stun)
        {
            AbilityDef d = new AbilityDef();
            d.id = id; d.name = name; d.desc = desc; d.cost = cost; d.power = power; d.heal = heal; d.aoe = aoe; d.guardBreak = guardBreak; d.stun = stun;
            Abilities[id] = d;
        }

        static void Hero(string id, string name, string title, string blurb, Color primary, Color accent,
            int hp, int mp, int atk, int def, int res, int spd, int luck,
            int hpL, int mpL, int atkL, int defL, int resL, int spdL,
            string weapon, string armor, string oa, string ob)
        {
            HeroDef d = new HeroDef();
            d.id = id; d.name = name; d.title = title; d.blurb = blurb; d.primary = primary; d.accent = accent;
            d.baseHp = hp; d.baseMp = mp; d.baseAtk = atk; d.baseDef = def; d.baseRes = res; d.baseSpd = spd; d.baseLuck = luck;
            d.hpPerLevel = hpL; d.mpPerLevel = mpL; d.atkPerLevel = atkL; d.defPerLevel = defL; d.resPerLevel = resL; d.spdPerLevel = spdL;
            d.weapon = weapon; d.armor = armor; d.orbA = oa; d.orbB = ob;
            Heroes[id] = d;
        }

        static void Enemy(string id, string name, Color primary, Color accent, int hp, int mp, int atk, int def, int res, int spd, int xp, int credits, int scale, string[] skills, bool boss)
        {
            EnemyDef d = new EnemyDef();
            d.id = id; d.name = name; d.primary = primary; d.accent = accent;
            d.hp = hp; d.mp = mp; d.atk = atk; d.def = def; d.res = res; d.spd = spd; d.xp = xp; d.credits = credits;
            d.scale = scale; d.skills = skills; d.boss = boss;
            Enemies[id] = d;
        }

        public static void Init()
        {
            if (Items.Count > 0) return;

            Ab("overload", "Overload Strike", "Hammer blow that ignores half the target guard.", 4, 26, false, false, true, false);
            Ab("mendpulse", "Mend Pulse", "Restore HP to one ally.", 5, 34, true, false, false, false);
            Ab("staticlance", "Static Lance", "Arcing bolt that strikes one enemy.", 6, 30, false, false, false, false);
            Ab("gravewell", "Gravewell", "Crushing field that strikes all enemies.", 12, 24, false, true, false, true);
            Ab("harpoonvolley", "Harpoon Volley", "Three chained harpoon throws.", 7, 22, false, false, false, false);
            Ab("ironhide", "Ironhide", "Brace: halve incoming damage for this battle.", 6, 0, false, false, false, false);
            Ab("siphon", "Siphon Arc", "Drain HP from one enemy.", 8, 20, false, false, false, false);
            Ab("finisher", "Scrap Finisher", "Devastating blow against a staggered foe.", 10, 52, false, false, true, true);

            Add("w_wrench", "Klinewright Wrench", "A 40kg foundry wrench, notched from years of pry-work.", 0, SlotType.Weapon, 12, 0, 0, 0, 0, 0, 0, false, true, false, null);
            Add("w_hammer", "Breaker Hammer", "Heavy head on a shockwood shaft. Slow, but it argues well.", 320, SlotType.Weapon, 22, 0, 0, 0, 0, -1, 0, true, true, false, null);
            Add("w_rod", "Signal Rod", "Conductive rod tuned to the ward's dead carrier bands.", 0, SlotType.Weapon, 6, 0, 2, 0, 10, 0, 0, false, true, false, null);
            Add("w_conduit", "Arc Conduit", "Repurposed reactor coupling. Burns bright.", 420, SlotType.Weapon, 10, 0, 6, 0, 24, 0, 2, true, true, false, new string[] { "staticlance" });
            Add("w_harpoon", "Tether Harpoon", "Outrider harpoon with a reclaim winch.", 0, SlotType.Weapon, 15, 0, 0, 0, 4, 2, 2, false, true, false, null);
            Add("w_cleaver", "Slag Cleaver", "Wide blade ground from a press die.", 380, SlotType.Weapon, 26, -2, 0, 0, 0, 1, 3, true, true, false, null);

            Add("a_vest", "Patched Work Vest", "Fireproof weave, patched with tariff tags.", 0, SlotType.Armor, 0, 6, 4, 0, 0, 0, 0, false, true, false, null);
            Add("a_plate", "Foundry Plate", "Bolted plate over ballistic weave.", 300, SlotType.Armor, 0, 14, 8, 20, 0, -1, 0, true, true, false, null);
            Add("a_shawl", "Signal Shawl", "Woven with copper thread; hums near live conduit.", 0, SlotType.Armor, 0, 5, 10, 0, 12, 1, 0, false, true, false, null);
            Add("a_weave", "Hardweave Coat", "Layered composite, cut for movement.", 340, SlotType.Armor, 0, 11, 14, 10, 6, 2, 0, true, true, false, null);
            Add("a_rig", "Outrider Rig", "Light frame with impact struts.", 0, SlotType.Armor, 0, 8, 6, 6, 0, 4, 1, false, true, false, null);

            Orb("o_emblem", "Ember Emblem", "Grants Overload Strike. Sockets into any orb port.", new string[] { "overload" }, 4, 0, 0, 0, 0, 0);
            Orb("o_mend", "Mend Filament", "Grants Mend Pulse.", new string[] { "mendpulse" }, 0, 0, 0, 0, 6, 0);
            Orb("o_lance", "Lance Shard", "Grants Static Lance.", new string[] { "staticlance" }, 0, 0, 2, 0, 8, 0);
            Orb("o_grave", "Gravewell Node", "Grants Gravewell. Heavy, bright, angry.", new string[] { "gravewell" }, 0, 0, 4, 0, 14, -1);
            Orb("o_volley", "Volley Spool", "Grants Harpoon Volley.", new string[] { "harpoonvolley" }, 2, 0, 0, 0, 4, 2);
            Orb("o_hide", "Ironhide Cell", "Grants Ironhide brace.", new string[] { "ironhide" }, 0, 6, 4, 10, 0, 0);
            Orb("o_siphon", "Siphon Bead", "Grants Siphon Arc.", new string[] { "siphon" }, 0, 0, 3, 0, 10, 0);
            Orb("o_fin", "Finisher Cog", "Grants Scrap Finisher.", new string[] { "finisher" }, 8, 0, 0, 0, 0, 2);
            Orb("o_might", "Might Core", "Pure stat core: +8 attack.", null, 8, 0, 0, 0, 0, 0);
            Orb("o_bulwark", "Bulwark Core", "Pure stat core: +10 defence, +6 resistance.", null, 0, 10, 6, 14, 0, 0);
            Orb("o_flow", "Flow Core", "Pure stat core: +14 MP, +3 speed.", null, 0, 0, 2, 0, 14, 3);
            Orb("o_sentinel", "Sentinel Core", "Trophy core from the Ashglass Sentinel.", null, 12, 10, 12, 20, 10, 2);

            Add("c_potion", "Repair Salve", "Restores 60 HP to one ally.", 60, SlotType.Consumable, 0, 0, 0, 0, 0, 0, 0, true, true, true, null);
            Items["c_potion"].healHp = 60;
            Add("c_mana", "Coolant Vial", "Restores 24 MP to one ally.", 80, SlotType.Consumable, 0, 0, 0, 0, 0, 0, 0, true, true, true, null);
            Items["c_mana"].healMp = 24;
            Add("c_revive", "Spark Cell", "Revives a fallen ally with 40% HP.", 150, SlotType.Consumable, 0, 0, 0, 0, 0, 0, 0, true, true, true, null);
            Items["c_revive"].revivePct = 40;
            Add("c_smoke", "Smoke Capsule", "Escapes a non-boss fight.", 40, SlotType.Consumable, 0, 0, 0, 0, 0, 0, 0, true, true, true, null);
            Items["c_smoke"].escape = true;
            Add("c_elixir", "Full Charge", "Restores 120 HP and 60 MP.", 220, SlotType.Consumable, 0, 0, 0, 0, 0, 0, 0, true, true, true, null);
            Items["c_elixir"].healHp = 120; Items["c_elixir"].healMp = 60;

            Add("q_core", "Ignition Core", "Salvaged ignition core, still warm. Three are needed.", 0, SlotType.Key, 0, 0, 0, 0, 0, 0, 0, false, false, false, null);
            Add("x_scrap", "Salvaged Plating", "Sellable scrap. The Rustline Exchange takes it.", 45, SlotType.Key, 0, 0, 0, 0, 0, 0, 0, false, true, false, null);
            Add("x_chip", "Data Chip", "Ward ledger chip. Sells well.", 120, SlotType.Key, 0, 0, 0, 0, 0, 0, 0, false, true, false, null);

            Hero("vex", "Vex Korran", "Foundry Breaker",
                "Twenty years on the Vharn press line. Carries the crew's grief and a hammer.",
                new Color(0.86f, 0.42f, 0.13f), new Color(0.95f, 0.85f, 0.35f),
                220, 30, 34, 26, 18, 12, 8, 26, 4, 6, 5, 3, 1, "w_wrench", "a_vest", "o_emblem", "o_hide");
            Hero("sable", "Sable Kir", "Signal Witch",
                "Reads the dead carrier bands under the ward. Talks to machines that stopped listening.",
                new Color(0.16f, 0.78f, 0.82f), new Color(0.75f, 0.95f, 1f),
                150, 90, 20, 16, 30, 18, 12, 14, 12, 3, 3, 6, 2, "w_rod", "a_shawl", "o_lance", "o_mend");
            Hero("grist", "Grist Vale", "Outrider",
                "Runs the Slagmarch lines on a tether harpoon. Owes the slums everything.",
                new Color(0.62f, 0.34f, 0.86f), new Color(0.95f, 0.55f, 0.85f),
                180, 50, 30, 18, 20, 26, 16, 20, 7, 5, 3, 4, 4, "w_harpoon", "a_rig", "o_volley", "o_siphon");

            Enemy("scrapper", "Slagmarch Scrapper", new Color(0.42f, 0.42f, 0.34f), new Color(0.85f, 0.35f, 0.2f),
                120, 12, 20, 10, 8, 14, 26, 40, 1, new string[] { "scrapper" }, false);
            Enemy("drone", "Rustline Drone", new Color(0.3f, 0.34f, 0.42f), new Color(0.2f, 0.9f, 0.85f),
                90, 26, 18, 12, 16, 20, 24, 36, 1, new string[] { "drone" }, false);
            Enemy("hulk", "Foundry Hulk", new Color(0.36f, 0.3f, 0.28f), new Color(0.95f, 0.6f, 0.15f),
                260, 20, 30, 20, 14, 9, 60, 90, 2, new string[] { "hulk" }, false);
            Enemy("kell", "Foreman-Kell Grisk", new Color(0.5f, 0.24f, 0.2f), new Color(1f, 0.55f, 0.1f),
                520, 60, 40, 24, 22, 16, 160, 240, 2, new string[] { "kell" }, true);
            Enemy("sentinel", "Ashglass Sentinel", new Color(0.1f, 0.12f, 0.18f), new Color(0.35f, 0.95f, 1f),
                760, 120, 46, 28, 30, 18, 300, 500, 3, new string[] { "sentinel" }, true);

            ShopStock.Add("c_potion"); ShopStock.Add("c_mana"); ShopStock.Add("c_revive"); ShopStock.Add("c_smoke"); ShopStock.Add("c_elixir");
            ShopStock.Add("w_hammer"); ShopStock.Add("w_conduit"); ShopStock.Add("w_cleaver");
            ShopStock.Add("a_plate"); ShopStock.Add("a_weave");
            ShopStock.Add("o_might"); ShopStock.Add("o_bulwark"); ShopStock.Add("o_flow"); ShopStock.Add("o_lance"); ShopStock.Add("o_mend");
            ShopStock.Add("o_emblem"); ShopStock.Add("o_volley"); ShopStock.Add("o_hide"); ShopStock.Add("o_fin");
        }

        public static int XpForLevel(int level) { return 40 + (level - 1) * 55; }

        public static List<AbilityDef> AbilitiesFor(HeroState h)
        {
            var list = new List<AbilityDef>();
            if (h == null) return list;
            AddFrom(h.weapon, list);
            AddFrom(h.armor, list);
            AddFrom(h.orbA, list);
            AddFrom(h.orbB, list);
            return list;
        }

        static void AddFrom(string id, List<AbilityDef> list)
        {
            if (string.IsNullOrEmpty(id)) return;
            ItemDef it = Item(id);
            if (it != null && it.grants != null)
            {
                foreach (var g in it.grants) { var a = Ability(g); if (a != null && !list.Contains(a)) list.Add(a); }
            }
            OrbDef ob = Orb(id);
            if (ob != null && ob.grants != null)
            {
                foreach (var g in ob.grants) { var a = Ability(g); if (a != null && !list.Contains(a)) list.Add(a); }
            }
        }
    }

    public class SaveState
    {
        public int version = 4;
        public Vector3 pos;
        public int credits;
        public QuestStage quest;
        public int cores;
        public bool bossDown;
        public bool sentinelDown;
        public float playtime;
        public List<HeroSave> party = new List<HeroSave>();
        public List<InvEntry> inv = new List<InvEntry>();
        public List<string> takenPickups = new List<string>();
        public string musicCue;
    }

    public class HeroSave
    {
        public string id;
        public int level;
        public int xp;
        public int hp;
        public int mp;
        public string weapon;
        public string armor;
        public string orbA;
        public string orbB;
    }

    public static class Save
    {
        public static string Path { get { return System.IO.Path.Combine(Application.persistentDataPath, "slagfall_save.json"); } }

        public static void Write(SaveState s)
        {
            try { System.IO.File.WriteAllText(Path, UnityEngine.JsonUtility.ToJson(s, true)); } catch (Exception e) { Debug.Log("Save failed: " + e.Message); }
        }

        public static SaveState Read()
        {
            try
            {
                if (!System.IO.File.Exists(Path)) return null;
                SaveState s = UnityEngine.JsonUtility.FromJson<SaveState>(System.IO.File.ReadAllText(Path));
                if (s == null || s.party == null || s.party.Count == 0) return null;
                return s;
            }
            catch { return null; }
        }

        public static bool Exists() { return System.IO.File.Exists(Path); }
    }

    public static class Mat
    {
        static readonly Dictionary<string, Material> Cache = new Dictionary<string, Material>();
        static readonly Dictionary<string, Texture2D> TexCache = new Dictionary<string, Texture2D>();
        static readonly Dictionary<string, Font> FontCache = new Dictionary<string, Font>();
        static Shader _std;

        static Shader Find(string[] names)
        {
            for (int i = 0; i < names.Length; i++)
            {
                Shader s = Shader.Find(names[i]);
                if (s != null) return s;
            }
            return Shader.Find("Diffuse");
        }

        public static Shader StandardShader { get { return _std ?? (_std = Find(new string[] { "Universal Render Pipeline/Lit", "Standard", "Universal Render Pipeline/Simple Lit", "Diffuse" })); } }

        public static Material Get(string key, Color color, float metallic, float smooth, Color emission, float emissionPower)
        {
            Material m;
            if (Cache.TryGetValue(key, out m) && m != null) return m;
            Shader s = StandardShader;
            if (s == null) m = new Material(Shader.Find("Diffuse"));
            else m = new Material(s);
            m.name = "Slag_" + key;
            SetColor(m, "_Color", color);
            SetColor(m, "_BaseColor", color);
            SetFloat(m, "_Metallic", metallic);
            SetFloat(m, "_Smoothness", smooth);
            SetFloat(m, "_Glossiness", smooth);
            SetFloat(m, "_SpecularGlossiness", smooth);
            SetColor(m, "_EmissionColor", emission * emissionPower);
            SetColor(m, "_EmissiveColor", emission * emissionPower);
            if (m.HasProperty("_GlossMapScale")) SetFloat(m, "_GlossMapScale", smooth);
            Cache[key] = m;
            return m;
        }

        static void SetColor(Material m, string name, Color c)
        {
            if (m == null || !m.HasProperty(name)) return;
            try { m.SetColor(name, c); } catch { }
        }

        static void SetFloat(Material m, string name, float v)
        {
            if (m == null || !m.HasProperty(name)) return;
            try { m.SetFloat(name, v); } catch { }
        }

        public static Material Metal(string key, Color c, float rough)
        { return Get("metal_" + key, c, 0.85f, Mathf.Clamp01(1f - rough), Color.black, 0f); }

        public static Material Paint(string key, Color c)
        { return Get("paint_" + key, c, 0.1f, 0.35f, Color.black, 0f); }

        public static Material Neon(string key, Color c, float power)
        { return Get("neon_" + key + "_" + power.ToString("0.0"), c, 0f, 0.6f, c, power); }

        public static Material Glass(string key, Color c)
        { return Get("glass_" + key, new Color(c.r, c.g, c.b, 0.35f), 0.2f, 0.95f, c * 0.35f, 1f); }

        public static Material Grime(string key, Color a, Color b, int scale)
        {
            string k = "grime_" + key;
            Material m = Cache.ContainsKey(k) ? Cache[k] : null;
            if (m != null) return m;
            m = Get("grime_" + key, a, 0.5f, 0.45f, Color.black, 0f);
            Texture2D t = Noise(key, a, b, scale);
            if (t != null) m.mainTexture = t;
            Cache[k] = m;
            return m;
        }

        public static Texture2D Noise(string key, Color a, Color b, int scale)
        {
            Texture2D t;
            if (TexCache.TryGetValue(key, out t) && t != null) return t;
            int size = 128;
            t = new Texture2D(size, size, TextureFormat.RGBA32, true);
            t.wrapMode = TextureWrapMode.Repeat;
            t.filterMode = FilterMode.Bilinear;
            float[,] n = new float[size, size];
            System.Random rnd = new System.Random(key.GetHashCode());
            for (int y = 0; y < size; y++)
                for (int x = 0; x < size; x++)
                    n[x, y] = (float)rnd.NextDouble();
            for (int pass = 0; pass < 3; pass++)
            {
                float[,] o = (float[,])n.Clone();
                for (int y = 0; y < size; y++)
                    for (int x = 0; x < size; x++)
                    {
                        float sum = 0; int cnt = 0;
                        for (int dy = -1; dy <= 1; dy++)
                            for (int dx = -1; dx <= 1; dx++)
                            {
                                int xx = (x + dx + size) % size;
                                int yy = (y + dy + size) % size;
                                sum += n[xx, yy]; cnt++;
                            }
                        o[x, y] = sum / cnt;
                    }
                n = o;
            }
            Color[] px = new Color[size * size];
            for (int y = 0; y < size; y++)
                for (int x = 0; x < size; x++)
                {
                    float v = Mathf.Clamp01(n[x, y] * 1.6f - 0.3f);
                    float streak = Mathf.Clamp01(Mathf.Sin((x * 0.35f) + Mathf.Sin(y * 0.07f) * 3f) * 0.5f + 0.5f);
                    v = Mathf.Clamp01(v * 0.75f + streak * 0.25f);
                    px[y * size + x] = Color.Lerp(a, b, v);
                }
            t.SetPixels(px);
            t.Apply();
            TexCache[key] = t;
            return t;
        }

        public static Material Floor(string key, Color a, Color b) { return Grime(key, a, b, 6); }

        public static UnityEngine.Font Font(int size, bool bold)
        {
            string key = size + "_" + bold;
            UnityEngine.Font f;
            if (FontCache.TryGetValue(key, out f) && f != null) return f;
            f = null;
            try { f = Resources.GetBuiltinResource<UnityEngine.Font>("LegacyRuntime.ttf"); } catch { }
            if (f == null) { try { f = Resources.GetBuiltinResource<UnityEngine.Font>("Arial.ttf"); } catch { } }
            if (f == null) { try { f = UnityEngine.Font.CreateDynamicFontFromOSFont(bold ? "Arial Bold" : "Arial", size); } catch { } }
            if (f == null) f = UnityEngine.Font.CreateDynamicFontFromOSFont("Courier New", size);
            FontCache[key] = f;
            return f;
        }
    }

    public static class Sfx
    {
        static AudioClip _blip, _hit, _hurt, _win, _lose, _step, _ui;
        static AudioSource _src;
        static float _vol = 0.5f;

        public static void Init(GameObject go)
        {
            if (_src != null) return;
            _src = go.AddComponent<AudioSource>();
            _src.volume = _vol;
            _blip = Tone("blip", 880f, 0.06f, 0.6f);
            _ui = Tone("ui", 520f, 0.05f, 0.4f);
            _hit = Noise("hit", 0.16f, 900f);
            _hurt = Noise("hurt", 0.22f, 300f);
            _step = Noise("step", 0.06f, 160f);
            _win = Arp("win", new float[] { 523f, 659f, 784f, 1046f }, 0.13f);
            _lose = Arp("lose", new float[] { 392f, 330f, 262f, 196f }, 0.2f);
        }

        public static void Play(string cue)
        {
            if (_src == null) return;
            AudioClip c;
            switch (cue)
            {
                case "blip": c = _blip; break;
                case "ui": c = _ui; break;
                case "hit": c = _hit; break;
                case "hurt": c = _hurt; break;
                case "step": c = _step; break;
                case "win": c = _win; break;
                case "lose": c = _lose; break;
                default: c = _blip; break;
            }
            if (c != null) _src.PlayOneShot(c, _vol);
        }

        static AudioClip Tone(string name, float freq, float dur, float amp)
        {
            int rate = 22050;
            int n = Mathf.Max(1, (int)(rate * dur));
            float[] d = new float[n];
            for (int i = 0; i < n; i++)
            {
                float t = (float)i / rate;
                float env = Mathf.Sin(Mathf.PI * (float)i / n);
                d[i] = Mathf.Sin(2f * Mathf.PI * freq * t) * env * amp;
            }
            AudioClip c = AudioClip.Create(name, n, 1, rate, false);
            c.SetData(d, 0);
            return c;
        }

        static AudioClip Noise(string name, float dur, float cutoff)
        {
            int rate = 22050;
            int n = Mathf.Max(1, (int)(rate * dur));
            float[] d = new float[n];
            float prev = 0f;
            System.Random rnd = new System.Random(name.GetHashCode());
            float a = Mathf.Clamp01(cutoff / 1000f);
            for (int i = 0; i < n; i++)
            {
                float w = (float)(rnd.NextDouble() * 2.0 - 1.0);
                prev = prev + (w - prev) * a;
                float env = 1f - (float)i / n;
                d[i] = prev * env * env * 0.9f;
            }
            AudioClip c = AudioClip.Create(name, n, 1, rate, false);
            c.SetData(d, 0);
            return c;
        }

        static AudioClip Arp(string name, float[] notes, float per)
        {
            int rate = 22050;
            int n = (int)(rate * per * notes.Length);
            float[] d = new float[n];
            for (int i = 0; i < n; i++)
            {
                int idx = Mathf.Min(notes.Length - 1, i / Mathf.Max(1, (int)(rate * per)));
                float t = (float)(i % Mathf.Max(1, (int)(rate * per))) / rate;
                float env = Mathf.Cos(Mathf.PI * 0.5f * (float)(i % Mathf.Max(1, (int)(rate * per))) / (rate * per));
                d[i] = (Mathf.Sin(2f * Mathf.PI * notes[idx] * t) * 0.5f + Mathf.Sin(4f * Mathf.PI * notes[idx] * t) * 0.18f) * env * 0.5f;
            }
            AudioClip c = AudioClip.Create(name, n, 1, rate, false);
            c.SetData(d, 0);
            return c;
        }
    }
}
