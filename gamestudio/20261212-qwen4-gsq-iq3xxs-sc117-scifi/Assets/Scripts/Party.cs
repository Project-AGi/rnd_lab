using System.Collections.Generic;
using UnityEngine;

namespace Slagfall
{
    public class Party
    {
        public List<HeroState> Members = new List<HeroState>();

        public void Init()
        {
            Members.Clear();
            string[] ids = { "vex", "sable", "grist" };
            foreach (var id in ids)
            {
                var h = Db.Hero(id);
                if (h == null) continue;
                var s = new HeroState();
                s.id = id;
                s.level = 1;
                s.xp = 0;
                s.hp = h.baseHp;
                s.mp = h.baseMp;
                s.weapon = h.weapon;
                s.armor = h.armor;
                s.orbA = h.orbA;
                s.orbB = h.orbB;
                Members.Add(s);
            }
        }

        public int MaxHpOf(HeroState m) { return m.MaxHp() + m.BonusHp(); }
        public int MaxMpOf(HeroState m) { return m.MaxMp() + m.BonusMp(); }
        public int AtkOf(HeroState m) { return m.BaseAtk() + m.BonusAtk(); }
        public int DefOf(HeroState m) { return m.BaseDef() + m.BonusDef(); }

        public void ClampVitals()
        {
            foreach (var m in Members)
            {
                int mh = MaxHpOf(m);
                int mm = MaxMpOf(m);
                if (m.hp > mh) m.hp = mh;
                if (m.mp > mm) m.mp = mm;
                if (m.hp < 0) m.hp = 0;
                if (m.mp < 0) m.mp = 0;
            }
        }

        public void GiveXp(int amount)
        {
            foreach (var m in Members)
            {
                m.xp += amount;
                var h = Db.Hero(m.id);
                if (h == null) continue;
                while (m.xp >= Db.XpForLevel(m.level) && m.level < 20)
                {
                    m.xp -= Db.XpForLevel(m.level);
                    m.level++;
                    m.hp = Mathf.Min(m.hp + h.hpPerLevel, MaxHpOf(m));
                    m.mp = Mathf.Min(m.mp + h.mpPerLevel, MaxMpOf(m));
                }
            }
            ClampVitals();
        }

        public void FullHeal()
        {
            foreach (var m in Members)
            {
                m.hp = MaxHpOf(m);
                m.mp = MaxMpOf(m);
            }
        }

        public List<HeroSave> ToSave()
        {
            var list = new List<HeroSave>();
            foreach (var m in Members)
            {
                var h = new HeroSave();
                h.id = m.id;
                h.level = m.level;
                h.xp = m.xp;
                h.hp = m.hp;
                h.mp = m.mp;
                h.weapon = m.weapon;
                h.armor = m.armor;
                h.orbA = m.orbA;
                h.orbB = m.orbB;
                list.Add(h);
            }
            return list;
        }

        public void Load(SaveState s)
        {
            Members.Clear();
            foreach (var hs in s.party)
            {
                if (hs == null) continue;
                var m = new HeroState();
                m.id = hs.id;
                m.level = hs.level;
                m.xp = hs.xp;
                m.hp = hs.hp;
                m.mp = hs.mp;
                m.weapon = hs.weapon;
                m.armor = hs.armor;
                m.orbA = hs.orbA;
                m.orbB = hs.orbB;
                Members.Add(m);
            }
            if (Members.Count == 0) Init();
            ClampVitals();
        }
    }

    public class Shop : MonoBehaviour
    {
        public void Open()
        {
            if (Game.Instance == null) return;
            Game.Instance.State = Game.ExploreState;
            ShopUI.Open();
            Sfx.Play("blip");
        }
    }

    public static class ShopUI
    {
        public static bool Active;
        public static bool Selling;
        public static int Selected;

        public static void Open()
        {
            Active = true;
            Selling = false;
            Selected = 0;
        }

        public static void Draw()
        {
            if (!Active) return;
            int w = Screen.width;
            int h = Screen.height;
            int boxW = Mathf.Min(620, w - 40);
            int boxH = Mathf.Min(460, h - 40);
            int x = (w - boxW) / 2;
            int y = (h - boxH) / 2;
            Gui.Panel(x, y, boxW, boxH, Selling ? "SELL" : "RUSTLINE EXCHANGE", new Color(0.3f, 0.9f, 0.5f));
            Gui.Text(x + boxW - 190, y + 12, "Credits: " + Game.Instance.Inv.Credits, Mat.Font(14, true), new Color(0.3f, 0.95f, 0.55f));

            List<string> stock = Selling ? GetSellable() : Db.ShopStock;
            int shown = Mathf.Min(stock.Count, 11);
            for (int i = 0; i < shown; i++)
            {
                var item = Db.Item(stock[i]);
                if (item == null) continue;
                bool sel = i == Selected;
                var r = new Rect(x + 16, y + 46 + i * 28, boxW - 32, 26);
                GUI.color = sel ? new Color(0.16f, 0.22f, 0.28f, 0.95f) : new Color(0.08f, 0.09f, 0.12f, 0.9f);
                GUI.Box(r, "");
                GUI.color = Color.white;
                if (GUI.Button(r, "", new GUIStyle())) { Selected = i; Sfx.Play("ui"); }
                string price = Selling ? (item.price / 2).ToString() : item.price.ToString();
                Gui.Text(r.x + 8, r.y + 4, item.name, Mat.Font(13, sel), sel ? new Color(0.95f, 0.8f, 0.4f) : Color.white);
                Gui.Text(r.x + boxW - 130, r.y + 4, price + " cr", Mat.Font(13, false), new Color(0.85f, 0.9f, 0.95f));
            }

            if (stock.Count > 0 && Selected < stock.Count)
            {
                var item = Db.Item(stock[Selected]);
                if (item != null)
                {
                    Gui.Wrap(x + 16, y + 46 + shown * 28 + 4, boxW - 32, 40, item.desc, Mat.Font(12, false), new Color(0.75f, 0.78f, 0.82f));
                    if (!Selling)
                    {
                        if (Gui.Button(x + 16, y + boxH - 44, 130, 32, "BUY")) Buy(item);
                    }
                    else
                    {
                        if (Gui.Button(x + 16, y + boxH - 44, 130, 32, "SELL")) Sell(item);
                    }
                }
            }
            if (Gui.Button(x + 160, y + boxH - 44, 130, 32, Selling ? "BACK" : "SELL MODE")) { Selling = !Selling; Selected = 0; Sfx.Play("ui"); }
            if (Gui.Button(x + boxW - 150, y + boxH - 44, 130, 32, "CLOSE")) { Active = false; if (Game.Instance != null) Game.Instance.State = Game.ExploreState; Sfx.Play("ui"); }

            Event e = Event.current;
            if (e != null && e.type == EventType.KeyDown)
            {
                if (e.keyCode == KeyCode.DownArrow) { Selected = (Selected + 1) % Mathf.Max(1, shown); e.Use(); }
                if (e.keyCode == KeyCode.UpArrow) { Selected = (Selected + shown - 1) % Mathf.Max(1, shown); e.Use(); }
                if (e.keyCode == KeyCode.Escape) { Active = false; if (Game.Instance != null) Game.Instance.State = Game.ExploreState; e.Use(); }
            }
        }

        static void Buy(ItemDef item)
        {
            if (Game.Instance.Inv.Credits < item.price) { Sfx.Play("hurt"); return; }
            Game.Instance.Inv.Credits -= item.price;
            Game.Instance.Inv.Add(item.id, 1);
            Sfx.Play("ui");
        }

        static void Sell(ItemDef item)
        {
            if (Game.Instance.Inv.Count(item.id) <= 0) { Sfx.Play("hurt"); return; }
            Game.Instance.Inv.Remove(item.id, 1);
            Game.Instance.Inv.Credits += Mathf.Max(1, item.price / 2);
            Sfx.Play("ui");
        }

        static List<string> GetSellable()
        {
            var list = new List<string>();
            foreach (var entry in Game.Instance.Inv.Entries)
            {
                var item = Db.Item(entry.id);
                if (item != null && item.sellable && entry.count > 0) list.Add(entry.id);
            }
            return list;
        }
    }
}
