using System.Collections.Generic;
using UnityEngine;

namespace Slagfall {
  public class Quest {
    public QuestStage Stage = QuestStage.NotStarted;
    public int CoresCollected;
    public bool BossDown;
    public bool BossPending;
    public bool SentinelDown => Stage == QuestStage.Complete;
    public string Objective;
    public void Init() { 
      Stage = QuestStage.NotStarted;
      CoresCollected = 0;
      BossDown = false;
      BossPending = false;
      Objective = "Explore the Kettle Ward";
    }

    public void StartQuest() {
      Stage = QuestStage.CoresNeeded;
      Objective = "Collect 3 Ignition Cores in the Slagmarch";
    }

    public void AddCore() {
      if (Stage != QuestStage.CoresNeeded) return;
      CoresCollected++;
      if (CoresCollected >= 3) {
        Stage = QuestStage.CoresLoaded;
        Objective = "Install cores at the Reactor Console";
      } else {
        Objective = "Collect Ignition Cores (" + CoresCollected + "/3)";
      }
    }

    public void LoadCores() {
      if (Stage == QuestStage.CoresNeeded && CoresCollected >= 3) {
        Stage = QuestStage.CoresLoaded;
        Objective = "Defeat Foreman-Kell Grisk in the Reactor";
      }
    }

    public void OnBossDefeated() {
      if (Stage == QuestStage.CoresLoaded) {
        BossDown = true;
        BossPending = false;
        Stage = QuestStage.Complete;
        Objective = "The ward is warm. Quest complete.";
        // Reward
        if (Game.Instance != null) {
          Game.Instance.Inv.Credits += 500;
          Game.Instance.Party.GiveXp(200);
          Game.Instance.Inv.Add("o_sentinel", 1);
          Sfx.Play("win");
        }
      }
    }

    public void Load(SaveState s) {
      Stage = s.quest;
      CoresCollected = s.cores;
      BossDown = s.bossDown;
      BossPending = (Stage == QuestStage.CoresLoaded);
      UpdateObjective();
    }

    public void OnBattleWon() { UpdateObjective(); }
    public void Evaluate() { UpdateObjective(); }

    void UpdateObjective() {
      switch (Stage) {
        case QuestStage.NotStarted: Objective = "Explore the Kettle Ward"; break;
        case QuestStage.CoresNeeded: Objective = "Collect Ignition Cores (" + CoresCollected + "/3)"; break;
        case QuestStage.CoresLoaded: Objective = "Defeat Foreman-Kell Grisk"; break;
        case QuestStage.BossDown: Objective = "The Sentinel is down"; break;
        case QuestStage.Complete: Objective = "Quest complete"; break;
      }
    }
  }

  public class ReactorConsole : MonoBehaviour {
    public void Use() {
      if (Game.Instance == null) return;
      var q = Game.Instance.Quest;
      if (q.Stage == QuestStage.CoresNeeded && q.CoresCollected >= 3) {
        q.LoadCores();
        Dialog.Show("Reactor Console", "Three cores detected. Ignition sequence armed. Foreman-Kell Grisk blocks the core chamber.");
        // Trigger boss encounter
        Game.Instance.StartBattle(new List<string> { "kell" }, true);
      } else if (q.Stage == QuestStage.CoresLoaded) {
        Dialog.Show("Reactor Console", "Foreman-Kell holds the chamber. Defeat him to wake the Sentinel.");
      } else if (q.Stage == QuestStage.Complete) {
        Dialog.Show("Reactor Console", "The reactor hums steady. The ward is warm.");
      } else {
        Dialog.Show("Reactor Console", "The reactor is cold. Cores are needed to ignite.");
      }
    }
  }
}
