using System.Collections.Generic;
using UnityEngine;

namespace Slagfall
{
    public enum MenuTab { Status, Items, Gear, Quest, Save }

    public static class MenuUi
    {
        public static bool Active;
        public static MenuTab Tab = MenuTab.Status;
        public static int MemberIndex;
        public static int GearSlot;
        public static int ItemIndex;
        public static int OrbIndex;
        public static string Note;
        public static float NoteTimer;

        public static void Open()
        {
            Active = true;
            Tab = MenuTab.Status;
            MemberIndex = 0;
            GearSlot = 0;
            ItemIndex = 0;
            OrbIndex = 0;
            Note = null;
        }

        public static void Close() { Active = false; Note = null; }

        public static HeroState Current()
        {
            var g = Game.Instance;
            if (g == null || g.Party == null || g.Party.Members.Count == 0) return null;
            if (MemberIndex >= g.Party.Members.Count) MemberIndex = 0;
            return g.Party.Members[MemberIndex];
        }

        public static void HandleInput()
        {
            var e = Event.current;
            if (e == null) return;
            if (e.type != EventType.KeyDown) return;
            bool handled = true;
            switch (Tab)
            {
                case MenuTab.Status:
                    if (e.keyCode == KeyCode.DownArrow || e.keyCode == KeyCode.S) MemberIndex = Next(MemberIndex, 1);
                    else if (e.keyCode == KeyCode.UpArrow || e.keyCode == KeyCode.W) MemberIndex = Next(MemberIndex, -1);
                    break;
                case MenuTab.Items:
                    if (e.keyCode == KeyCode.DownArrow || e.keyCode == KeyCode.S) ItemIndex = (ItemIndex + 1) % Mathf.Max(1, ItemList().Count);
                    else if (e.keyCode == KeyCode.UpArrow || e.keyCode == KeyCode.W) ItemIndex = (ItemIndex + ItemList().Count - 1) % Mathf.Max(1, ItemList().Count);
                    else if (e.keyCode == KeyCode.Return || e.keyCode == KeyCode.E || e.keyCode == KeyCode.Space) UseSelected();
                    break;
                case MenuTab.Gear:
                    if (e.keyCode == KeyCode.DownArrow || e.keyCode == KeyCode.S) MemberIndex = Next(MemberIndex, 1);
                    else if (e.keyCode == KeyCode.UpArrow || e.keyCode == KeyCode.W) MemberIndex = Next(MemberIndex, -1);
                    else if (e.keyCode == KeyCode.Tab || e.keyCode == KeyCode.LeftArrow) GearSlot = (GearSlot + 2) % 4;
                    else if (e.keyCode == KeyCode.RightArrow) GearSlot = (GearSlot + 1) % 4;
                    else if (e.keyCode == KeyCode.Return || e.keyCode == KeyCode.E || e.keyCode == KeyCode.Space) OpenOrbPicker();
                    else if (e.keyCode == KeyCode.Delete || e.keyCode == KeyCode.Backspace) UnequipSlot();
                    break;
                case MenuTab.Quest:
                    break;
                case MenuTab.Save:
                    if (e.keyCode == KeyCode.Return || e.keyCode == KeyCode.E || e.keyCode == KeyCode.Space) DoSave();
                    break;
            }
            if (handled && Tab != MenuTab.Quest) e.Use();
        }

        static int Next(int idx, int delta)
        {
            int n = Game.Instance.Party.Members.Count;
            if (n == 0) return 0;
            return (idx + delta + n) % n;
        }

        public static List<InvEntry> ItemList()
        {
            var list = new List<InvEntry>();
            var g = Game.Instance;
            if (g == null || g.Inv == null) return list;
            foreach (var entry in g.Inv.Entries)
            {
                if (entry.count <= 0) continue;
                var it = Db.Item(entry.id);
                if (it != null && it.consumable) list.Add(entry);
            }
            return list;
        }

        public static void UseSelected()
        {
            var g = Game.Instance;
            var list = ItemList();
            if (g == null || list.Count == 0) { Note = "No usable items."; return; }
            if (ItemIndex >= list.Count) ItemIndex = list.Count - 1;
            ItemUse.UseInField(list[ItemIndex].id, Current());
        }

        public static void OpenOrbPicker()
        {
            var m = Current();
            if (m == null) return;
            GearSlot = (GearSlot == 0 || GearSlot == 1) ? 2 : 3;
            OrbIndex = 0;
            Sfx.Play("blip");
        }

        public static void UnequipSlot()
        {
            var m = Current();
            if (m == null) return;
            string id = null;
            if (GearSlot == 0) { id = m.weapon; m.weapon = null; }
            else if (GearSlot == 1) { id = m.armor; m.armor = null; }
            else if (GearSlot == 2) { id = m.orbA; m.orbA = null; }
            else { id = m.orbB; m.orbB = null; }
            if (id != null) { Game.Instance.Inv.Add(id, 1); Note = "Unequipped " + NameOf(id) + "."; Sfx.Play("ui"); }
            Game.Instance.Party.ClampVitals();
        }

        public static string NameOf(string id)
        {
            var it = Db.Item(id);
            if (it != null) return it.name;
            var ob = Db.Orb(id);
            if (ob != null) return ob.name;
            return id;
        }

        public static void DoSave()
        {
            Game.Instance.SaveGame();
            Note = "Progress saved.";
            Sfx.Play("win");
        }

        public static void Draw(int x, int y, int w, int h)
        {
            Gui.Panel(x, y, w, h, "MENU", new Color(0.4f, 0.65f, 0.85f));
            string[] tabs = { "STATUS", "ITEMS", "GEAR", "QUEST", "SAVE" };
            int tw = (w - 30) / 5;
            for (int i = 0; i < tabs.Length; i++)
            {
                bool sel = (int)Tab == i;
                var r = new Rect(x + 15 + i * tw, y + 34, tw - 6, 26);
                if (GUI.Button(r, tabs[i], TabStyle(sel, 12)))
                {
                    Tab = (MenuTab)i;
                    ItemIndex = 0;
                    GearSlot = 0;
                    OrbIndex = 0;
                    Sfx.Play("ui");
                }
            }
            switch (Tab)
            {
                case MenuTab.Status: DrawStatus(x + 15, y + 70, w - 30, h - 120); break;
                case MenuTab.Items: DrawItems(x + 15, y + 70, w - 30, h - 120); break;
                case MenuTab.Gear: DrawGear(x + 15, y + 70, w - 30, h - 120); break;
                case MenuTab.Quest: DrawQuest(x + 15, y + 70, w - 30, h - 120); break;
                case MenuTab.Save: DrawSave(x + 15, y + 70, w - 30, h - 120); break;
            }
            if (NoteTimer > 0f)
            {
                Gui.Text(x + 15, y + h - 34, Note, Mat.Font(13, true), new Color(0.95f, 0.8f, 0.4f));
            }
            Gui.Text(x + w - 190, y + h - 34, "[Esc] close  [Enter] confirm", Mat.Font(11, false), new Color(0.6f, 0.65f, 0.72f));
        }

        static GUIStyle TabStyle(bool sel, int size)
        {
            var s = new GUIStyle();
            s.font = Mat.Font(size, sel);
            s.fontSize = size;
            s.alignment = TextAnchor.MiddleCenter;
            s.normal.textColor = sel ? new Color(0.08f, 0.09f, 0.11f) : new Color(0.85f, 0.88f, 0.92f);
            return s;
        }

        public static void DrawStatus(int x, int y, int w, int h)
        {
            var g = Game.Instance;
            var m = Current();
            if (m == null) return;
            var hd = Db.Hero(m.id);
            int rowH = 30;
            int i = 0;
            foreach (var mem in g.Party.Members)
            {
                var hh = Db.Hero(mem.id);
                bool sel = mem == m;
                int maxHp = mem.MaxHp() + mem.BonusHp();
                int maxMp = mem.MaxMp() + mem.BonusMp();
                var bg = new Rect(x, y + i * rowH, w, rowH - 4);
                GUI.color = sel ? new Color(0.16f, 0.22f, 0.28f, 0.95f) : new Color(0.09f, 0.1f, 0.13f, 0.9f);
                GUI.Box(bg, "");
                GUI.color = Color.white;
                if (GUI.Button(bg, "", new GUIStyle())) { MemberIndex = g.Party.Members.IndexOf(mem); Sfx.Play("ui"); }
                Gui.Text(bg.x + 8, bg.y + 4, hh.name + "  Lv" + mem.level, Mat.Font(13, true), sel ? new Color(0.95f, 0.8f, 0.4f) : Color.white);
                Gui.Bar(bg.x + 190, bg.y + 6, 120, 10, mem.hp, maxHp, new Color(0.35f, 0.85f, 0.45f));
                Gui.Text(bg.x + 316, bg.y + 2, mem.hp + "/" + maxHp, Mat.Font(11, false), Color.white);
                Gui.Bar(bg.x + 390, bg.y + 6, 100, 10, mem.mp, maxMp, new Color(0.35f, 0.55f, 0.95f));
                Gui.Text(bg.x + 496, bg.y + 2, mem.mp + "/" + maxMp, Mat.Font(11, false), Color.white);
                i++;
            }
            int sy = y + i * rowH + 10;
            int maxHpT = m.MaxHp() + m.BonusHp();
            int maxMpT = m.MaxMp() + m.BonusMp();
            Gui.Text(x, sy, hd.name + " \u2014 " + hd.title, Mat.Font(16, true), hd.accent);
            Gui.Wrap(x, sy + 24, w, 34, hd.blurb, Mat.Font(12, false), new Color(0.75f, 0.78f, 0.82f));
            int xpNeed = Db.XpForLevel(m.level);
            Gui.Text(x, sy + 60, "LEVEL " + m.level + "   XP " + m.xp + " / " + xpNeed, Mat.Font(13, true), new Color(0.95f, 0.8f, 0.4f));
            Gui.Bar(x + 260, sy + 64, 180, 10, m.xp, xpNeed, new Color(0.9f, 0.7f, 0.25f));
            int by = sy + 88;
            Gui.Text(x, by, "HP " + m.hp + "/" + maxHpT + "    MP " + m.mp + "/" + maxMpT, Mat.Font(13, false), Color.white);
            Gui.Text(x, by + 22, "ATTACK " + (m.BaseAtk() + m.BonusAtk()) + "   DEFENCE " + (m.BaseDef() + m.BonusDef()) + "   RESIST " + (m.BaseRes() + m.BonusRes()), Mat.Font(13, false), Color.white);
            Gui.Text(x, by + 44, "SPEED " + (m.BaseSpd() + m.BonusSpd()) + "   LUCK " + (hd.baseLuck), Mat.Font(13, false), Color.white);
            string wName = m.weapon != null ? NameOf(m.weapon) : "none";
            string aName = m.armor != null ? NameOf(m.armor) : "none";
            string oA = m.orbA != null ? NameOf(m.orbA) : "none";
            string oB = m.orbB != null ? NameOf(m.orbB) : "none";
            Gui.Text(x, by + 66, "WEAPON " + wName + "   ARMOUR " + aName, Mat.Font(12, false), new Color(0.7f, 0.85f, 0.95f));
            Gui.Text(x, by + 86, "ORB PORTS " + oA + " / " + oB, Mat.Font(12, false), new Color(0.7f, 0.85f, 0.95f));
            var abs = Db.AbilitiesFor(m);
            string abText = abs.Count == 0 ? "none equipped" : string.Join<string>(", ", abs.ConvertAll(a => a.name));
            Gui.Wrap(x, by + 106, w, 40, "BATTLE COMMANDS: " + abText, Mat.Font(12, false), new Color(0.9f, 0.75f, 0.45f));
        }

        public static void DrawItems(int x, int y, int w, int h)
        {
            var g = Game.Instance;
            var list = ItemList();
            Gui.Text(x, y, "ITEMS  (use on the chosen hero)", Mat.Font(14, true), new Color(0.95f, 0.8f, 0.4f));
            var m = Current();
            if (m != null) Gui.Text(x, y + 22, "Target: " + Db.Hero(m.id).name, Mat.Font(12, false), new Color(0.7f, 0.85f, 0.95f));
            int iy = y + 48;
            if (list.Count == 0) { Gui.Text(x, iy, "No usable items.", Mat.Font(13, false), new Color(0.7f, 0.72f, 0.75f)); return; }
            for (int i = 0; i < list.Count && i < 9; i++)
            {
                var it = Db.Item(list[i].id);
                if (it == null) continue;
                bool sel = i == ItemIndex;
                var r = new Rect(x, iy + i * 28, w, 26);
                GUI.color = sel ? new Color(0.18f, 0.22f, 0.26f, 0.95f) : new Color(0.09f, 0.1f, 0.13f, 0.9f);
                GUI.Box(r, "");
                GUI.color = Color.white;
                if (GUI.Button(r, "", new GUIStyle())) { ItemIndex = i; UseSelected(); }
                Gui.Text((int)(r.x + 8), (int)(r.y + 4), it.name + "  x" + list[i].count, Mat.Font(13, sel), sel ? new Color(0.95f, 0.8f, 0.4f) : Color.white);
                Gui.Wrap(r.x + 240, r.y + 4, w - 250, 22, it.desc, Mat.Font(11, false), new Color(0.72f, 0.75f, 0.8f));
            }
            Gui.Text(x, iy + 9 * 28 + 6, "[Enter] use item on target hero", Mat.Font(11, false), new Color(0.6f, 0.65f, 0.72f));
        }

        public static void DrawGear(int x, int y, int w, int h)
        {
            var g = Game.Instance;
            var m = Current();
            if (m == null) return;
            int i = 0;
            foreach (var mem in g.Party.Members)
            {
                var hh = Db.Hero(mem.id);
                bool sel = mem == m;
                var r = new Rect(x, y + i * 28, w, 26);
                GUI.color = sel ? new Color(0.16f, 0.22f, 0.28f, 0.95f) : new Color(0.09f, 0.1f, 0.13f, 0.9f);
                GUI.Box(r, "");
                GUI.color = Color.white;
                if (GUI.Button(r, "", new GUIStyle())) { MemberIndex = g.Party.Members.IndexOf(mem); GearSlot = 0; Sfx.Play("ui"); }
                Gui.Text((int)(r.x + 8), (int)(r.y + 4), hh.name + " Lv" + mem.level, Mat.Font(13, sel), sel ? new Color(0.95f, 0.8f, 0.4f) : Color.white);
                i++;
            }
            int sy = y + i * 28 + 12;
            string[] slotNames = { "WEAPON", "ARMOUR", "ORB PORT A", "ORB PORT B" };
            string[] slotIds = { m.weapon, m.armor, m.orbA, m.orbB };
            for (int s = 0; s < 4; s++)
            {
                bool sel = s == GearSlot;
                var r = new Rect(x, sy + s * 28, 300, 26);
                GUI.color = sel ? new Color(0.18f, 0.22f, 0.26f, 0.95f) : new Color(0.09f, 0.1f, 0.13f, 0.9f);
                GUI.Box(r, "");
                GUI.color = Color.white;
                if (GUI.Button(r, "", new GUIStyle())) { GearSlot = s; Sfx.Play("ui"); }
                Gui.Text((int)(r.x + 8), (int)(r.y + 5), slotNames[s] + ": " + (slotIds[s] != null ? NameOf(slotIds[s]) : "empty"), Mat.Font(12, sel), sel ? new Color(0.95f, 0.8f, 0.4f) : Color.white);
            }
            int px = x + 320;
            var options = OptionsFor(m, GearSlot);
            Gui.Text(px, sy, "EQUIP (credits " + g.Inv.Credits + ")", Mat.Font(13, true), new Color(0.95f, 0.8f, 0.4f));
            for (int o = 0; o < options.Count && o < 8; o++)
            {
                var r = new Rect(px, sy + 22 + o * 26, w - 320, 24);
                bool sel = o == OrbIndex && GearSlot >= 2;
                GUI.color = sel ? new Color(0.18f, 0.22f, 0.26f, 0.95f) : new Color(0.09f, 0.1f, 0.13f, 0.9f);
                GUI.Box(r, "");
                GUI.color = Color.white;
                if (GUI.Button(r, "", new GUIStyle())) { EquipOption(m, GearSlot, options[o]); OrbIndex = o; }
                Gui.Text((int)(r.x + 8), (int)(r.y + 4), options[o], Mat.Font(11, false), new Color(0.8f, 0.84f, 0.88f));
            }
            Gui.Text(px, sy + 22 + 8 * 26 + 4, "[Del] unequip slot   [Enter] equip", Mat.Font(11, false), new Color(0.6f, 0.65f, 0.72f));
        }

        public static List<string> OptionsFor(HeroState m, int slot)
        {
            var list = new List<string>();
            var g = Game.Instance;
            foreach (var e in g.Inv.Entries)
            {
                if (e.count <= 0) continue;
                var it = Db.Item(e.id);
                if (it != null && (slot == 0 && it.slot == SlotType.Weapon || slot == 1 && it.slot == SlotType.Armor))
                    list.Add("[" + e.count + "] " + it.name + "  " + StatLine(it));
                else if (it == null)
                {
                    var ob = Db.Orb(e.id);
                    if (ob != null && (slot == 2 || slot == 3)) list.Add("[" + e.count + "] " + ob.name + "  " + OrbLine(ob));
                }
            }
            return list;
        }

        public static string StatLine(ItemDef it)
        {
            var parts = new List<string>();
            if (it.atk != 0) parts.Add("ATK " + (it.atk > 0 ? "+" : "") + it.atk);
            if (it.def != 0) parts.Add("DEF " + (it.def > 0 ? "+" : "") + it.def);
            if (it.res != 0) parts.Add("RES " + (it.res > 0 ? "+" : "") + it.res);
            if (it.hp != 0) parts.Add("HP " + (it.hp > 0 ? "+" : "") + it.hp);
            if (it.mp != 0) parts.Add("MP " + (it.mp > 0 ? "+" : "") + it.mp);
            if (it.spd != 0) parts.Add("SPD " + (it.spd > 0 ? "+" : "") + it.spd);
            return parts.Count == 0 ? "" : string.Join<string>("  ", parts.ToArray());
        }

        public static string OrbLine(OrbDef ob)
        {
            var parts = new List<string>();
            if (ob.grants != null && ob.grants.Length > 0)
            {
                foreach (var gid in ob.grants)
                {
                    var a = Db.Ability(gid);
                    if (a != null) parts.Add(a.name);
                }
            }
            if (ob.atk != 0) parts.Add("ATK " + (ob.atk > 0 ? "+" : "") + ob.atk);
            if (ob.def != 0) parts.Add("DEF " + (ob.def > 0 ? "+" : "") + ob.def);
            if (ob.res != 0) parts.Add("RES " + (ob.res > 0 ? "+" : "") + ob.res);
            if (ob.hp != 0) parts.Add("HP " + (ob.hp > 0 ? "+" : "") + ob.hp);
            if (ob.mp != 0) parts.Add("MP " + (ob.mp > 0 ? "+" : "") + ob.mp);
            if (ob.spd != 0) parts.Add("SPD " + (ob.spd > 0 ? "+" : "") + ob.spd);
            return string.Join<string>("  ", parts.ToArray());
        }

        public static void EquipOption(HeroState m, int slot, string option)
        {
            int bracket = option.IndexOf(']');
            if (bracket < 0) return;
            int count = int.Parse(option.Substring(1, bracket - 1));
            string rest = option.Substring(bracket + 1).Trim();
            int sp = rest.IndexOf("  ");
            string name = sp > 0 ? rest.Substring(0, sp) : rest;
            string id = FindId(name, slot);
            if (id == null) return;
            if (Game.Instance.Inv.Count(id) < count) return;
            string current = slot == 0 ? m.weapon : slot == 1 ? m.armor : slot == 2 ? m.orbA : m.orbB;
            if (current == id) { Note = "Already equipped."; return; }
            Game.Instance.Inv.Remove(id, 1);
            if (current != null) Game.Instance.Inv.Add(current, 1);
            if (slot == 0) m.weapon = id;
            else if (slot == 1) m.armor = id;
            else if (slot == 2) m.orbA = id;
            else m.orbB = id;
            Game.Instance.Party.ClampVitals();
            Note = "Equipped " + NameOf(id) + ".";
            Sfx.Play("ui");
        }

        static string FindId(string itemName, int slot)
        {
            foreach (var kv in Db.Items)
            {
                ItemDef it = kv.Value;
                if (it.name != itemName) continue;
                if (slot == 0 && it.slot == SlotType.Weapon) return it.id;
                if (slot == 1 && it.slot == SlotType.Armor) return it.id;
            }
            foreach (var kv in Db.Orbs)
            {
                if (kv.Value.name == itemName && (slot == 2 || slot == 3)) return kv.Key;
            }
            return null;
        }

        public static void DrawQuest(int x, int y, int w, int h)
        {
            var q = Game.Instance.Quest;
            Gui.Text(x, y, "ACTIVE CONTRACT \u2014 COLD IRON", Mat.Font(16, true), new Color(0.95f, 0.8f, 0.4f));
            Gui.Wrap(x, y + 28, w, 60, q.Objective, Mat.Font(14, false), Color.white);
            string stage = q.Stage.ToString();
            Gui.Text(x, y + 96, "Stage: " + stage + "   Cores: " + q.CoresCollected + "/3", Mat.Font(13, false), new Color(0.8f, 0.84f, 0.88f));
            Gui.Text(x, y + 120, "Foreman-Kell Grisk: " + (q.BossDown ? "DOWN" : "ALIVE"), Mat.Font(13, false), new Color(0.8f, 0.84f, 0.88f));
            Gui.Text(x, y + 144, "Ashglass Sentinel: " + (q.SentinelDown ? "DOWN" : (q.BossDown ? "ARMED" : "DORMANT")), Mat.Font(13, false), new Color(0.8f, 0.84f, 0.88f));
            Gui.Wrap(x, y + 176, w, 90, "Overseer Dask holds the ward ledger in the Kettle Ward. Scavenger Mott knows where the cores were stashed. The Vharn Reactor console arms the ignition.", Mat.Font(12, false), new Color(0.72f, 0.75f, 0.8f));
        }

        public static void DrawSave(int x, int y, int w, int h)
        {
            Gui.Text(x, y, "SAVE / LOAD", Mat.Font(16, true), new Color(0.95f, 0.8f, 0.4f));
            Gui.Text(x, y + 30, "Credits: " + Game.Instance.Inv.Credits + "    Play time: " + (int)Game.Instance.PlayTime / 60 + "m " + (int)Game.Instance.PlayTime % 60 + "s", Mat.Font(13, false), Color.white);
            if (Gui.Button(x, y + 60, 200, 34, "SAVE GAME")) DoSave();
            if (Gui.Button(x + 220, y + 60, 200, 34, "LOAD SAVE"))
            {
                Game.Instance.LoadGame();
                Game.Instance.Quest.Evaluate();
                Note = "Save loaded.";
                Sfx.Play("win");
            }
            Gui.Wrap(x, y + 110, w, 80, "Saving stores party levels, HP/MP, equipment, orb sockets, inventory, credits, quest stage and your exact position.", Mat.Font(12, false), new Color(0.72f, 0.75f, 0.8f));
            Gui.Wrap(x, y + 190, w, 60, "The Halcyon Rest Pod in the Kettle Ward also heals the party and writes a save for 50 credits.", Mat.Font(12, false), new Color(0.72f, 0.75f, 0.8f));
        }
    }

    public static class ItemUse
    {
        public static bool UseInField(string itemId, HeroState target)
        {
            var g = Game.Instance;
            if (g == null) return false;
            var it = Db.Item(itemId);
            if (it == null || !it.consumable) return false;
            if (g.Inv.Count(itemId) <= 0) return false;
            if (target == null && g.Party.Members.Count > 0) target = g.Party.Members[0];
            if (target == null) return false;

            if (it.revivePct > 0)
            {
                if (target.hp > 0) { MenuUi.Note = Db.Hero(target.id).name + " is not down."; return false; }
                g.Inv.Remove(itemId, 1);
                target.hp = Mathf.Max(1, (int)(target.MaxHp() * it.revivePct / 100f));
                MenuUi.Note = Db.Hero(target.id).name + " revived.";
                Sfx.Play("win");
                return true;
            }
            if (it.escape)
            {
                g.Inv.Remove(itemId, 1);
                g.Player.transform.position = new Vector3(-22f, 1f, 15f);
                if (g.Cam != null) g.Cam.Snap();
                MenuUi.Note = "Smoke capsule: back to the Halcyon Rest Pod.";
                Sfx.Play("ui");
                return true;
            }
            int maxHp = target.MaxHp() + target.BonusHp();
            int maxMp = target.MaxMp() + target.BonusMp();
            bool changed = false;
            if (it.healHp > 0 && target.hp < maxHp) { target.hp = Mathf.Min(maxHp, target.hp + it.healHp); changed = true; }
            if (it.healMp > 0 && target.mp < maxMp) { target.mp = Mathf.Min(maxMp, target.mp + it.healMp); changed = true; }
            if (!changed) { MenuUi.Note = "No effect on " + Db.Hero(target.id).name + "."; return false; }
            g.Inv.Remove(itemId, 1);
            MenuUi.Note = "Used " + it.name + " on " + Db.Hero(target.id).name + ".";
            Sfx.Play("ui");
            return true;
        }
    }
}
