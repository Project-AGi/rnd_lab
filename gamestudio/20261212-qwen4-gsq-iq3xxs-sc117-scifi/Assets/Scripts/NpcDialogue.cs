using UnityEngine;

namespace Slagfall {
  public class NpcDialogue : MonoBehaviour {
    public string speakerName;
    public string npcId;
    private bool _inDialogue;

    public void Talk() {
      if (Game.Instance == null) return;
      _inDialogue = true;
      Game.Instance.State = Game.GameState.Dialogue;
      Sfx.Play("blip");
      if (npcId == "dask") DaskDialogue();
      else if (npcId == "scavenger") ScavengerDialogue();
    }

    void DaskDialogue() {
      if (Game.Instance.Quest.Stage == QuestStage.NotStarted) {
        Game.Instance.Quest.StartQuest();
        Dialog.Show("Overseer Dask", "The Vharn Reactor is cold. I need three Ignition Cores from the Slagmarch scavengers. Bring them to the reactor console and I will strike the ignition.");
      } else if (Game.Instance.Quest.Stage == QuestStage.CoresNeeded) {
        Dialog.Show("Overseer Dask", "The cores are still out in the Slagmarch. Keep searching. The scavengers hoard them in the shanties.");
      } else if (Game.Instance.Quest.Stage == QuestStage.CoresLoaded) {
        Dialog.Show("Overseer Dask", "The reactor is primed. Foreman-Kell Grisk holds the core chamber. Put him down and the Sentinel will wake.");
      } else if (Game.Instance.Quest.Stage == QuestStage.BossDown) {
        Dialog.Show("Overseer Dask", "The Sentinel is down. The ward breathes again. You've earned your keep.");
      } else {
        Dialog.Show("Overseer Dask", "The Kettle Ward is warm again. Rest easy, hero.");
      }
      _inDialogue = false;
    }

    void ScavengerDialogue() {
      if (Game.Instance.Quest.Stage == QuestStage.CoresNeeded && Game.Instance.Quest.CoresCollected < 3) {
        Dialog.Show("Scavenger Mott", "Cores? Yeah, I got three stashed in the shanties. Follow the glow. Take what you need - the Reactor pays better than I do.");
      } else {
        Dialog.Show("Scavenger Mott", "Slagmarch's cold but we keep warm. The Reactor's hum keeps the lights on.");
      }
    }

    public bool InDialogue { get { return _inDialogue; } }
  }

  public static class Dialog {
    public static string Speaker;
    public static string Text;
    public static bool Active;

    public static void Show(string speaker, string text) {
      Speaker = speaker;
      Text = text;
      Active = true;
    }

    public static void Close() { Active = false; }

    public static void Draw() {
      if (!Active) return;
      int w = Screen.width;
      int h = Screen.height;
      int boxW = Mathf.Min(600, w - 40);
      int boxH = 100;
      int x = (w - boxW) / 2;
      int y = h - boxH - 20;
      // Frame
      Gui.Box(x, y, boxW, boxH, new Color(0.05f,0.05f,0.08f,0.95f), new Color(0.4f,0.6f,0.8f));
      // Speaker name
      Gui.Text(x + 15, y + 10, Speaker, Mat.Font(20, true), new Color(0.9f,0.7f,0.3f));
      // Body text
      Gui.Wrap(x + 15, y + 40, boxW - 30, boxH - 50, Text, Mat.Font(16, false), Color.white);
      // Close prompt
      Gui.Text(x + boxW - 120, y + boxH - 20, "[E] close", Mat.Font(12, false), new Color(0.6f,0.6f,0.7f));
      if (Input.GetKeyDown(KeyCode.E) || Input.GetKeyDown(KeyCode.Space) || Input.GetMouseButtonDown(0)) {
        Close();
        if (Game.Instance != null) Game.Instance.State = Game.GameState.Exploration;
      }
    }
  }
}
