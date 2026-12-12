using UnityEngine;

namespace Slagfall {
  public class InnRest : MonoBehaviour {
    public int Cost = 50;

    public void Use() {
      if (Game.Instance == null) return;
      if (Game.Instance.Inv.Credits >= Cost) {
        Game.Instance.Inv.Credits -= Cost;
        Game.Instance.Party.FullHeal();
        Game.Instance.SaveGame();
        Dialog.Show("Halcyon Rest Pod", "Rest complete. Party fully restored. Progress saved.");
        Sfx.Play("win");
      } else {
        Dialog.Show("Halcyon Rest Pod", "Not enough credits. Rest costs " + Cost + " credits.");
      }
    }
  }
}
