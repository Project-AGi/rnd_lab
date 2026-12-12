using System.Collections.Generic;
using UnityEngine;

namespace Slagfall {
  public class Battle : MonoBehaviour {
    public enum Phase { Intro, TurnOrder, PlayerTurn, EnemyTurn, Victory, Defeat }
    public Phase CurrentPhase;
    public List<BattleUnit> Units = new List<BattleUnit>();
    public List<string> EnemyIds = new List<string>();
    public bool IsBoss;
    public int TurnIndex;
    public float AtbGauge;
    public string CommandMenu;
    public int SelectedCommand;
    public int SelectedTarget;
    public int SelectedAbility;
    public int SelectedItem;
    public List<string> Log = new List<string>();
    public float DamageFlash;

    public void StartBattle(List<string> enemyIds, bool isBoss) {
      EnemyIds = new List<string>(enemyIds);
      IsBoss = isBoss;
      Units.Clear();
      // Add party units
      foreach (var h in Game.Instance.Party.Members) {
        var u = new BattleUnit();
        u.Init(h);
        Units.Add(u);
      }
      // Add enemies
      foreach (var eid in enemyIds) {
        var e = new BattleUnit();
        e.InitEnemy(eid);
        Units.Add(e);
      }
      TurnIndex = 0;
      AtbGauge = 0f;
      CurrentPhase = Phase.TurnOrder;
      CommandMenu = "Main";
      SelectedCommand = 0;
      SelectedTarget = 0;
      Log.Clear();
      AddLog("Battle start!");
      Sfx.Play("ui");
    }

    public void Teardown() { Units.Clear(); Log.Clear(); }
    void Update() {
      if (Game.Instance == null || Game.Instance.State != Game.GameState.Battle) return;
      switch (CurrentPhase) {
        case Phase.TurnOrder:
          AtbGauge += Time.deltaTime * 30f;
          if (AtbGauge >= 100f) {
            AtbGauge = 0f;
            if (TurnIndex < Units.Count) {
              var u = Units[TurnIndex];
              if (u.IsAlive) {
                if (u.IsAlly) {
                  CurrentPhase = Phase.PlayerTurn;
                  CommandMenu = "Main";
                  SelectedCommand = 0;
                } else {
                  CurrentPhase = Phase.EnemyTurn;
                }
              } else {
                TurnIndex++;
              }
            } else {
              TurnIndex = 0;
            }
          }
          break;
        case Phase.PlayerTurn:
          HandlePlayerInput();
          break;
        case Phase.EnemyTurn:
          HandleEnemyAI();
          break;
        case Phase.Victory:
          if (Input.GetKeyDown(KeyCode.E) || Input.GetKeyDown(KeyCode.Space)) {
            Game.Instance.EndBattle(true);
            CurrentPhase = Phase.TurnOrder;
          }
          break;
        case Phase.Defeat:
          if (Input.GetKeyDown(KeyCode.E) || Input.GetKeyDown(KeyCode.Space)) {
            Game.Instance.Respawn();
            CurrentPhase = Phase.TurnOrder;
          }
          break;
      }
      if (DamageFlash > 0f) DamageFlash -= Time.deltaTime;
    }

    void HandlePlayerInput() {
      var unit = Units[TurnIndex];
      if (CommandMenu == "Main") {
        if (Input.GetKeyDown(KeyCode.DownArrow)) SelectedCommand = (SelectedCommand + 1) % 5;
        if (Input.GetKeyDown(KeyCode.UpArrow)) SelectedCommand = (SelectedCommand + 4) % 5;
        if (Input.GetKeyDown(KeyCode.Return) || Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.E)) {
          switch (SelectedCommand) {
            case 0: CommandMenu = "Attack"; SelectedTarget = 0; break;
            case 1: CommandMenu = "Ability"; SelectedAbility = 0; break;
            case 2: CommandMenu = "Item"; SelectedItem = 0; break;
            case 3: ExecuteDefend(unit); break;
            case 4: ExecuteFlee(); break;
          }
          Sfx.Play("ui");
        }
      } else if (CommandMenu == "Attack") {
        if (Input.GetKeyDown(KeyCode.DownArrow)) SelectedTarget = (SelectedTarget + 1) % EnemyCount();
        if (Input.GetKeyDown(KeyCode.UpArrow)) SelectedTarget = (SelectedTarget + EnemyCount() - 1) % EnemyCount();
        if (Input.GetKeyDown(KeyCode.Return) || Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.E)) {
          ExecuteAttack(unit, GetEnemyTarget());
        }
        if (Input.GetKeyDown(KeyCode.Backspace) || Input.GetMouseButtonDown(1)) CommandMenu = "Main";
      } else if (CommandMenu == "Ability") {
        var abilities = GetAbilities(unit);
        if (abilities.Count > 0) {
          if (Input.GetKeyDown(KeyCode.DownArrow)) SelectedAbility = (SelectedAbility + 1) % abilities.Count;
          if (Input.GetKeyDown(KeyCode.UpArrow)) SelectedAbility = (SelectedAbility + abilities.Count - 1) % abilities.Count;
          if (Input.GetKeyDown(KeyCode.Return) || Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.E)) {
            var ab = abilities[SelectedAbility];
            if (unit.Hp != null) {
              if (unit.Mp >= ab.cost) {
                ExecuteAbility(unit, ab);
              } else {
                AddLog("Not enough MP!");
              }
            }
          }
        }
        if (Input.GetKeyDown(KeyCode.Backspace) || Input.GetMouseButtonDown(1)) CommandMenu = "Main";
      } else if (CommandMenu == "Item") {
        var items = GetBattleItems();
        if (items.Count > 0) {
          if (Input.GetKeyDown(KeyCode.DownArrow)) SelectedItem = (SelectedItem + 1) % items.Count;
          if (Input.GetKeyDown(KeyCode.UpArrow)) SelectedItem = (SelectedItem + items.Count - 1) % items.Count;
          if (Input.GetKeyDown(KeyCode.Return) || Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.E)) {
            ExecuteItem(unit, items[SelectedItem]);
          }
        }
        if (Input.GetKeyDown(KeyCode.Backspace) || Input.GetMouseButtonDown(1)) CommandMenu = "Main";
      }
    }

    void ExecuteAttack(BattleUnit attacker, BattleUnit target) {
      int dmg = Mathf.Max(1, attacker.Atk - target.Def / 2);
      target.Hp -= dmg;
      AddLog(attacker.Name + " attacks " + target.Name + " for " + dmg);
      Sfx.Play("hit");
      DamageFlash = 0.3f;
      EndTurn();
    }

    void ExecuteAbility(BattleUnit attacker, AbilityDef ab) {
      attacker.Mp -= ab.cost;
      if (ab.heal) {
        var target = GetAllyTarget();
        target.Hp = Mathf.Min(target.MaxHp, target.Hp + ab.power);
        AddLog(attacker.Name + " heals " + target.Name + " for " + ab.power);
      } else {
        var target = GetEnemyTarget();
        int dmg = Mathf.Max(1, attacker.Atk + ab.power - target.Def / 2);
        target.Hp -= dmg;
        AddLog(attacker.Name + " uses " + ab.name + " on " + target.Name + " for " + dmg);
      }
      Sfx.Play("hit");
      DamageFlash = 0.3f;
      EndTurn();
    }

    void ExecuteDefend(BattleUnit unit) {
      unit.Defending = true;
      AddLog(unit.Name + " braces.");
      EndTurn();
    }

    void ExecuteFlee() {
      if (!IsBoss) {
        AddLog("Escaped!");
        Sfx.Play("ui");
        Game.Instance.EndBattle(false);
      } else {
        AddLog("Cannot flee from a boss!");
      }
    }

    void ExecuteItem(BattleUnit unit, string itemId) {
      var item = Db.Item(itemId);
      if (item == null) return;
      if (Game.Instance.Inv.Remove(itemId, 1)) {
        if (itemId == "c_potion") {
          var target = GetAllyTarget();
          target.Hp = Mathf.Min(target.MaxHp, target.Hp + 60);
          AddLog("Used Repair Salve on " + target.Name);
        } else if (itemId == "c_mana") {
          var target = GetAllyTarget();
          target.Mp = Mathf.Min(target.MaxMp, target.Mp + 24);
          AddLog("Used Coolant Vial on " + target.Name);
        } else if (itemId == "c_revive") {
          var target = GetDeadAlly();
          if (target != null) { target.Hp = (int)(target.MaxHp * 0.4f); AddLog("Revived " + target.Name); }
        } else if (itemId == "c_elixir") {
          var target = GetAllyTarget();
          target.Hp = Mathf.Min(target.MaxHp, target.Hp + 120);
          target.Mp = Mathf.Min(target.MaxMp, target.Mp + 60);
          AddLog("Used Full Charge on " + target.Name);
        }
        Sfx.Play("ui");
        EndTurn();
      }
    }

    void HandleEnemyAI() {
      var enemy = Units[TurnIndex];
      if (!enemy.IsAlive) { TurnIndex++; CurrentPhase = Phase.TurnOrder; return; }
      // Simple AI: attack lowest HP ally, or use skill
      BattleUnit target = null;
      int lowest = int.MaxValue;
      foreach (var u in Units) {
        if (u.IsAlly && u.IsAlive && u.Hp < lowest) { lowest = u.Hp; target = u; }
      }
      if (target != null) {
        int dmg = Mathf.Max(1, enemy.Atk - target.Def / 2);
        if (target.Defending) dmg /= 2;
        target.Hp -= dmg;
        AddLog(enemy.Name + " attacks " + target.Name + " for " + dmg);
        Sfx.Play("hurt");
        DamageFlash = 0.3f;
      }
      target.Defending = false;
      EndTurn();
    }

    void EndTurn() {
      // Check victory/defeat
      bool allEnemiesDead = true;
      bool allAlliesDead = true;
      foreach (var u in Units) {
        if (u.IsAlly && u.IsAlive) allAlliesDead = false;
        if (!u.IsAlly && u.IsAlive) allEnemiesDead = false;
      }
      if (allEnemiesDead) {
        CurrentPhase = Phase.Victory;
        GrantRewards();
        Sfx.Play("win");
        return;
      }
      if (allAlliesDead) {
        CurrentPhase = Phase.Defeat;
        Sfx.Play("lose");
        return;
      }
      TurnIndex = (TurnIndex + 1) % Units.Count;
      CurrentPhase = Phase.TurnOrder;
      AtbGauge = 0f;
    }

    void GrantRewards() {
      int totalXp = 0;
      int totalCredits = 0;
      foreach (var eid in EnemyIds) {
        var e = Db.Enemy(eid);
        if (e != null) { totalXp += e.xp; totalCredits += e.credits; }
      }
      Game.Instance.Inv.Credits += totalCredits;
      Game.Instance.Party.GiveXp(totalXp);
      AddLog("Victory! +" + totalXp + " XP, +" + totalCredits + " credits");
    }

    int EnemyCount() {
      int c = 0;
      foreach (var u in Units) if (!u.IsAlly && u.IsAlive) c++;
      return c;
    }

    BattleUnit GetEnemyTarget() {
      int idx = 0;
      foreach (var u in Units) {
        if (!u.IsAlly && u.IsAlive) {
          if (idx == SelectedTarget) return u;
          idx++;
        }
      }
      return Units[0];
    }

    BattleUnit GetAllyTarget() {
      return Units[0];
    }

    BattleUnit GetDeadAlly() {
      foreach (var u in Units) if (u.IsAlly && !u.IsAlive) return u;
      return null;
    }

    List<AbilityDef> GetAbilities(BattleUnit u) {
      var list = new List<AbilityDef>();
      if (u.HeroState == null) return list;
      var hero = Db.Hero(u.HeroState.id);
      if (hero == null) return list;
      // Abilities from equipped orbs
      if (u.HeroState.orbA != null) {
        var orb = Db.Orb(u.HeroState.orbA);
        if (orb != null && orb.grants != null) {
          foreach (var gid in orb.grants) {
            var ab = Db.Ability(gid);
            if (ab != null) list.Add(ab);
          }
        }
      }
      if (u.HeroState.orbB != null) {
        var orb = Db.Orb(u.HeroState.orbB);
        if (orb != null && orb.grants != null) {
          foreach (var gid in orb.grants) {
            var ab = Db.Ability(gid);
            if (ab != null) list.Add(ab);
          }
        }
      }
      return list;
    }

    List<string> GetBattleItems() {
      var list = new List<string>();
      foreach (var entry in Game.Instance.Inv.Entries) {
        if (entry.count > 0) {
          var item = Db.Item(entry.id);
          if (item != null && item.consumable) list.Add(entry.id);
        }
      }
      return list;
    }

    void AddLog(string msg) {
      Log.Add(msg);
      if (Log.Count > 6) Log.RemoveAt(0);
    }

    public void OnGUI() {
      if (Game.Instance == null || Game.Instance.State != Game.GameState.Battle) return;
      DrawBattleUI();
    }

    void DrawBattleUI() {
      // Battle background
      Gui.Box(0, 0, Screen.width, Screen.height, new Color(0.05f,0.05f,0.08f,0.9f), Color.clear);
      // Units
      int ux = 50;
      int uy = Screen.height / 2 - 50;
      foreach (var u in Units) {
        if (u.IsAlly) {
          Gui.Box(ux, uy, 120, 60, new Color(0.1f,0.15f,0.2f,0.9f), new Color(0.4f,0.6f,0.8f));
          Gui.Text(ux + 5, uy + 5, u.Name, Mat.Font(14, true), Color.white);
          Gui.Bar(ux + 5, uy + 25, 110, 12, u.Hp, u.MaxHp, new Color(0.3f,0.8f,0.4f));
          Gui.Text(ux + 5, uy + 40, u.Hp + "/" + u.MaxHp, Mat.Font(11, false), Color.white);
          ux += 130;
        } else {
          Gui.Box(ux, uy, 120, 60, new Color(0.2f,0.1f,0.1f,0.9f), new Color(0.8f,0.4f,0.3f));
          Gui.Text(ux + 5, uy + 5, u.Name, Mat.Font(14, true), Color.white);
          Gui.Bar(ux + 5, uy + 25, 110, 12, u.Hp, u.MaxHp, new Color(0.8f,0.3f,0.2f));
          Gui.Text(ux + 5, uy + 40, u.Hp + "/" + u.MaxHp, Mat.Font(11, false), Color.white);
          ux += 130;
        }
      }
      // ATB gauge
      Gui.Bar(50, Screen.height - 120, 200, 16, (int)AtbGauge, 100, new Color(0.9f,0.7f,0.2f));
      Gui.Text(50, Screen.height - 140, "ATB", Mat.Font(12, true), new Color(0.9f,0.7f,0.2f));
      // Command menu
      if (CurrentPhase == Phase.PlayerTurn) {
        int mx = Screen.width - 250;
        int my = Screen.height - 250;
        Gui.Box(mx, my, 200, 200, new Color(0.05f,0.05f,0.08f,0.95f), new Color(0.4f,0.6f,0.8f));
        if (CommandMenu == "Main") {
          string[] cmds = { "Attack", "Ability", "Item", "Defend", "Flee" };
          for (int i = 0; i < cmds.Length; i++) {
            Color c = (i == SelectedCommand) ? new Color(0.9f,0.7f,0.3f) : Color.white;
            Gui.Text(mx + 20, my + 20 + i * 30, cmds[i], Mat.Font(16, i == SelectedCommand), c);
          }
        } else if (CommandMenu == "Attack") {
          Gui.Text(mx + 20, my + 20, "Select target", Mat.Font(14, true), Color.white);
          int idx = 0;
          foreach (var u in Units) {
            if (!u.IsAlly && u.IsAlive) {
              Color c = (idx == SelectedTarget) ? new Color(0.9f,0.7f,0.3f) : Color.white;
              Gui.Text(mx + 20, my + 50 + idx * 25, u.Name, Mat.Font(14, false), c);
              idx++;
            }
          }
        } else if (CommandMenu == "Ability") {
          var unit = Units[TurnIndex];
          var abilities = GetAbilities(unit);
          Gui.Text(mx + 20, my + 20, "Abilities", Mat.Font(14, true), Color.white);
          for (int i = 0; i < abilities.Count; i++) {
            Color c = (i == SelectedAbility) ? new Color(0.9f,0.7f,0.3f) : Color.white;
            Gui.Text(mx + 20, my + 50 + i * 25, abilities[i].name + " (" + abilities[i].cost + " MP)", Mat.Font(12, false), c);
          }
        } else if (CommandMenu == "Item") {
          var items = GetBattleItems();
          Gui.Text(mx + 20, my + 20, "Items", Mat.Font(14, true), Color.white);
          for (int i = 0; i < items.Count; i++) {
            var item = Db.Item(items[i]);
            Color c = (i == SelectedItem) ? new Color(0.9f,0.7f,0.3f) : Color.white;
            Gui.Text(mx + 20, my + 50 + i * 25, item.name + " x" + Game.Instance.Inv.Count(items[i]), Mat.Font(12, false), c);
          }
        }
      }
      // Victory/Defeat
      if (CurrentPhase == Phase.Victory) {
        Gui.Box(Screen.width/2 - 150, Screen.height/2 - 50, 300, 100, new Color(0.1f,0.2f,0.1f,0.95f), new Color(0.4f,0.8f,0.4f));
        Gui.Text(Screen.width/2 - 100, Screen.height/2 - 30, "VICTORY!", Mat.Font(24, true), new Color(0.4f,0.9f,0.4f));
        Gui.Text(Screen.width/2 - 100, Screen.height/2 + 10, "[E] continue", Mat.Font(14, false), Color.white);
      }
      if (CurrentPhase == Phase.Defeat) {
        Gui.Box(Screen.width/2 - 150, Screen.height/2 - 50, 300, 100, new Color(0.2f,0.1f,0.1f,0.95f), new Color(0.8f,0.3f,0.2f));
        Gui.Text(Screen.width/2 - 80, Screen.height/2 - 30, "DEFEAT", Mat.Font(24, true), new Color(0.9f,0.4f,0.3f));
        Gui.Text(Screen.width/2 - 100, Screen.height/2 + 10, "[E] respawn at hotel", Mat.Font(14, false), Color.white);
      }
      // Log
      for (int i = 0; i < Log.Count; i++) {
        Gui.Text(50, 50 + i * 20, Log[i], Mat.Font(12, false), Color.white);
      }
    }
  }

  public class BattleUnit {
    public string Name;
    public bool IsAlly;
    public int Hp, MaxHp, Mp, MaxMp, Atk, Def;
    public bool Defending;
    public HeroState HeroState;

    public void Init(HeroState h) {
      HeroState = h;
      var hero = Db.Hero(h.id);
      Name = hero != null ? hero.name : h.id;
      IsAlly = true;
      MaxHp = h.hp > 0 ? h.hp : (hero != null ? hero.baseHp : 100);
      MaxMp = h.mp > 0 ? h.mp : (hero != null ? hero.baseMp : 30);
      Hp = h.hp;
      Mp = h.mp;
      Atk = hero != null ? hero.baseAtk : 20;
      Def = hero != null ? hero.baseDef : 10;
      // Add equipment bonuses
      if (h.weapon != null) {
        var w = Db.Item(h.weapon);
        if (w != null) { Atk += w.atk; Def += w.def; }
      }
      if (h.armor != null) {
        var a = Db.Item(h.armor);
        if (a != null) { Atk += a.atk; Def += a.def; Hp += a.hp; }
      }
      MaxHp = Hp;
      if (h.orbA != null) {
        var orb = Db.Orb(h.orbA);
        if (orb != null) { Atk += orb.atk; Def += orb.def; }
      }
      if (h.orbB != null) {
        var orb = Db.Orb(h.orbB);
        if (orb != null) { Atk += orb.atk; Def += orb.def; }
      }
    }

    public void InitEnemy(string id) {
      var e = Db.Enemy(id);
      Name = e != null ? e.name : id;
      IsAlly = false;
      Hp = e != null ? e.hp : 100;
      MaxHp = Hp;
      Mp = e != null ? e.mp : 20;
      MaxMp = Mp;
      Atk = e != null ? e.atk : 20;
      Def = e != null ? e.def : 10;
    }

    public bool IsAlive { get { return Hp > 0; } }
  }
}
