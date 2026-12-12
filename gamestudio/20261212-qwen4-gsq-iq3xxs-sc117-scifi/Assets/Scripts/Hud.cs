using UnityEngine;

namespace Slagfall {
  public class Hud : MonoBehaviour {
    public float LocationFlash;
    public void Draw() {
      if (Game.Instance == null) return;
      // Party HUD
      int x = 20;
      int y = 20;
      foreach (var m in Game.Instance.Party.Members) {
        var h = Db.Hero(m.id);
        if (h == null) continue;
        int maxHp = h.baseHp + (m.level - 1) * h.hpPerLevel;
        int maxMp = h.baseMp + (m.level - 1) * h.mpPerLevel;
        Gui.Box(x, y, 180, 50, new Color(0.05f,0.05f,0.08f,0.8f), new Color(0.4f,0.6f,0.8f));
        Gui.Text(x + 5, y + 5, h.name + " Lv" + m.level, Mat.Font(12, true), new Color(0.9f,0.7f,0.3f));
        Gui.Bar(x + 5, y + 22, 80, 10, m.hp, maxHp, new Color(0.3f,0.8f,0.4f));
        Gui.Bar(x + 90, y + 22, 80, 10, m.mp, maxMp, new Color(0.3f,0.5f,0.9f));
        y += 60;
      }
      // Quest objective
      Gui.Box(20, Screen.height - 80, 300, 60, new Color(0.05f,0.05f,0.08f,0.8f), new Color(0.9f,0.7f,0.3f));
      Gui.Text(30, Screen.height - 75, "QUEST", Mat.Font(12, true), new Color(0.9f,0.7f,0.3f));
      Gui.Wrap(30, Screen.height - 55, 280, 40, Game.Instance.Quest.Objective, Mat.Font(12, false), Color.white);
      // Credits
      Gui.Text(Screen.width - 150, 20, "Credits: " + Game.Instance.Inv.Credits, Mat.Font(14, true), new Color(0.3f,0.9f,0.5f));
      // Menu overlay
      if (Game.Instance.State == Game.GameState.Menu) {
        DrawMenu();
      }
      // Dialogue
      Dialog.Draw();
      // Shop
      ShopUI.Draw();
    }

    void DrawMenu() {
      int boxW = 600;
      int boxH = 400;
      int x = (Screen.width - boxW) / 2;
      int y = (Screen.height - boxH) / 2;
      Gui.Box(x, y, boxW, boxH, new Color(0.05f,0.05f,0.08f,0.95f), new Color(0.4f,0.6f,0.8f));
      Gui.Text(x + 20, y + 15, "MENU", Mat.Font(20, true), new Color(0.9f,0.7f,0.3f));
      // Party status
      int py = y + 50;
      foreach (var m in Game.Instance.Party.Members) {
        var h = Db.Hero(m.id);
        if (h == null) continue;
        int maxHp = h.baseHp + (m.level - 1) * h.hpPerLevel;
        int maxMp = h.baseMp + (m.level - 1) * h.mpPerLevel;
        Gui.Text(x + 20, py, h.name + " Lv" + m.level + "  HP:" + m.hp + "/" + maxHp + "  MP:" + m.mp + "/" + maxMp, Mat.Font(14, false), Color.white);
        py += 25;
      }
      // Equipment info
      py += 10;
      Gui.Text(x + 20, py, "EQUIPMENT", Mat.Font(14, true), new Color(0.9f,0.7f,0.3f));
      py += 25;
      foreach (var m in Game.Instance.Party.Members) {
        var h = Db.Hero(m.id);
        if (h == null) continue;
        string wName = m.weapon != null && Db.Item(m.weapon) != null ? Db.Item(m.weapon).name : "None";
        string aName = m.armor != null && Db.Item(m.armor) != null ? Db.Item(m.armor).name : "None";
        string oName = m.orbA != null && Db.Orb(m.orbA) != null ? Db.Orb(m.orbA).name : "None";
        Gui.Text(x + 20, py, h.name + ": " + wName + " / " + aName + " / " + oName, Mat.Font(12, false), Color.white);
        py += 22;
      }
      // Save button
      if (Gui.Button(x + boxW - 120, y + boxH - 40, 100, 30, "Save")) {
        Game.Instance.SaveGame();
        Sfx.Play("ui");
      }
      if (Gui.Button(x + 20, y + boxH - 40, 100, 30, "Close")) {
        Game.Instance.State = Game.GameState.Exploration;
      }
    }
  }

  public static class Gui {
    public static void Panel(int x, int y, int w, int h, string title, Color accent) { Box(x, y, w, h, new Color(0.05f,0.07f,0.1f,0.95f), accent); Text(x + 14, y + 10, title, Mat.Font(16, true), accent); }
    public static void Box(int x, int y, int w, int h, Color fill, Color border) {
      Color old = GUI.color;
      GUI.color = fill;
      GUI.Box(new Rect(x, y, w, h), "");
      GUI.color = border;
      GUI.Box(new Rect(x - 2, y - 2, w + 4, h + 4), "");
      GUI.color = old;
    }

    public static void Text(int x, int y, string text, Font font, Color color) {
      Color old = GUI.color;
      GUI.color = color;
      GUI.Label(new Rect(x, y, 400, 30), text, new GUIStyle() { font = font, fontSize = font != null ? font.fontSize : 14, normal = new GUIStyleState() { textColor = color } });
      GUI.color = old;
    }

    public static void Text(float x, float y, string text, Font font, Color color) { Text((int)x, (int)y, text, font, color); }
    public static void Wrap(float x, float y, int w, int h, string text, Font font, Color color) { Wrap((int)x, (int)y, w, h, text, font, color); }
    public static void Wrap(int x, int y, int w, int h, string text, Font font, Color color) {
      GUIStyle style = new GUIStyle();
      style.font = font;
      style.wordWrap = true;
      style.normal.textColor = color;
      GUI.Label(new Rect(x, y, w, h), text, style);
    }

    public static void Bar(float x, float y, int w, int h, int value, int max, Color color) { Bar((int)x, (int)y, w, h, value, max, color); }
    public static void Bar(int x, int y, int w, int h, int value, int max, Color color) {
      float pct = max > 0 ? (float)value / max : 0f;
      GUI.color = new Color(0.1f,0.1f,0.12f);
      GUI.Box(new Rect(x, y, w, h), "");
      GUI.color = color;
      GUI.Box(new Rect(x, y, w * pct, h), "");
      GUI.color = Color.white;
    }

    public static bool Button(int x, int y, int w, int h, string label) {
      Rect r = new Rect(x, y, w, h);
      Color old = GUI.color;
      GUI.color = new Color(0.15f,0.15f,0.2f);
      GUI.Box(r, "");
      GUI.color = new Color(0.4f,0.6f,0.8f);
      GUI.Box(new Rect(x-1, y-1, w+2, h+2), "");
      GUI.color = Color.white;
      return GUI.Button(r, label, new GUIStyle() { fontSize = 14, normal = new GUIStyleState() { textColor = Color.white } });
    }
  }
}
