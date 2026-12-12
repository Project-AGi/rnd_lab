using UnityEngine;
// Human fix: minimal HUD/menu, model shipped none.
public class Hud : MonoBehaviour {
    void OnGUI(){
        var gm=GameManager.Instance; if(gm==null)return;
        GUI.Label(new Rect(16,12,500,24),"Score "+gm.score+"  Wave "+gm.wave+"/"+GameManager.MAX_WAVE+"  Kills "+gm.kills);
        if(Player.Instance!=null) GUI.Label(new Rect(16,36,500,24),"HP "+Mathf.CeilToInt(Player.Instance.hp)+"/"+Mathf.CeilToInt(Player.Instance.maxHp));
        float w=320f,x=(Screen.width-w)/2f,y=Screen.height/2f-120f;
        if(gm.state==GameManager.State.Menu){
            GUI.Box(new Rect(x,y,w,220f),"NEON DRIFT");
            if(GUI.Button(new Rect(x+60,y+60,200,40),"Start")) gm.StartGame();
            GUI.Label(new Rect(x+20,y+120,280,60),"WASD move, mouse aim, auto-fire. Esc pause.");
            GUI.Label(new Rect(x+20,y+160,280,30),"High score "+gm.highScore+"  High wave "+gm.highWave);
        } else if(gm.state==GameManager.State.Paused){
            GUI.Box(new Rect(x,y,w,180f),"PAUSED");
            if(GUI.Button(new Rect(x+60,y+50,200,36),"Resume")) gm.Resume();
            if(GUI.Button(new Rect(x+60,y+100,200,36),"Quit to Menu")) gm.QuitToMenu();
        } else if(gm.state==GameManager.State.Upgrade){
            GUI.Box(new Rect(x,y,w,240f),"CHOOSE UPGRADE");
            for(int i=0;i<gm.pendingUpgrades.Count;i++){
                int idx=gm.pendingUpgrades[i];
                if(GUI.Button(new Rect(x+20,y+50+i*55,280,45),GameManager.UpgradeNames[idx]+" - "+GameManager.UpgradeDescs[idx])) gm.ChooseUpgrade(i);
            }
        } else if(gm.state==GameManager.State.GameOver||gm.state==GameManager.State.Victory){
            GUI.Box(new Rect(x,y,w,200f),gm.state==GameManager.State.Victory?"VICTORY":"GAME OVER");
            GUI.Label(new Rect(x+20,y+50,280,30),"Score "+gm.score+"  Wave "+gm.wave);
            if(GUI.Button(new Rect(x+60,y+100,200,40),"Restart")) gm.Restart();
            if(GUI.Button(new Rect(x+60,y+150,200,36),"Menu")) gm.QuitToMenu();
        }
    }
    void Update(){
        var gm=GameManager.Instance; if(gm==null)return;
        if(Input.GetKeyDown(KeyCode.Escape)){
            if(gm.state==GameManager.State.Playing)gm.Pause();
            else if(gm.state==GameManager.State.Paused)gm.Resume();
        }
        if(gm.state==GameManager.State.Menu&&Input.GetKeyDown(KeyCode.Return))gm.StartGame();
    }
}
