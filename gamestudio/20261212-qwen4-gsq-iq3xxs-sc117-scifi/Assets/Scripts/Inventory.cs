using System.Collections.Generic;
using UnityEngine;

namespace Slagfall {
  public class Inventory {
    public List<InvEntry> Entries = new List<InvEntry>();
    public List<string> TakenPickups = new List<string>();
    public int Credits = 200;

    public void Init() {
      Entries.Clear();
      TakenPickups.Clear();
      Credits = 200;
      Add("c_potion", 3);
      Add("c_mana", 2);
    }

    public void Add(string id, int count) {
      foreach (var e in Entries) {
        if (e.id == id) { e.count += count; return; }
      }
      Entries.Add(new InvEntry(id, count));
      // Quest: if core, notify quest
      if (id == "q_core" && Game.Instance != null) {
        Game.Instance.Quest.AddCore();
      }
    }

    public bool Remove(string id, int count) {
      foreach (var e in Entries) {
        if (e.id == id && e.count >= count) {
          e.count -= count;
          if (e.count <= 0) Entries.Remove(e);
          return true;
        }
      }
      return false;
    }

    public int Count(string id) {
      foreach (var e in Entries) if (e.id == id) return e.count;
      return 0;
    }

    public List<HeroSave> ToSave() {
      var list = new List<HeroSave>();
      foreach (var e in Entries) list.Add(new HeroSave() { id = e.id, level = e.count });
      return list;
    }

    public void Load(SaveState s) {
      Entries.Clear();
      Credits = s.credits;
      TakenPickups = s.takenPickups ?? new List<string>();
      foreach (var hs in s.inv) {
        if (hs != null) Entries.Add(new InvEntry(hs.id, hs.level));
      }
    }
  }

  public class Pickup : MonoBehaviour {
    public string itemId;
    public int count = 1;

    void OnTriggerEnter(Collider other) {
      if (other.GetComponent<PlayerController>() == null) return;
      if (Game.Instance == null) return;
      if (Game.Instance.Inv.TakenPickups.Contains(gameObject.name)) return;
      Game.Instance.Inv.Add(itemId, count);
      Game.Instance.Inv.TakenPickups.Add(gameObject.name);
      Destroy(gameObject);
      Sfx.Play("ui");
    }
  }
}
