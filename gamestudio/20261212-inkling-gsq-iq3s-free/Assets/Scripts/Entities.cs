using UnityEngine;
// Human fix: classes referenced by model code but never defined.
public static class SpriteFactory {
    static Sprite _s;
    public static Sprite PlayerSprite() { return Circle(new Color(0.3f,0.9f,1f)); }
    public static Sprite Circle(Color c) {
        if (_s == null) {
            var t = new Texture2D(32,32);
            for(int y=0;y<32;y++) for(int x=0;x<32;x++){
                float d=Vector2.Distance(new Vector2(x,y),new Vector2(15.5f,15.5f));
                t.SetPixel(x,y,d<15f?Color.white:Color.clear);
            }
            t.Apply(); _s=Sprite.Create(t,new Rect(0,0,32,32),new Vector2(.5f,.5f),32f);
        }
        return _s;
    }
    public static SpriteRenderer Add(GameObject go, Color c, float scale, int order=5){
        var r=go.AddComponent<SpriteRenderer>(); r.sprite=Circle(c); r.color=c; r.sortingOrder=order;
        go.transform.rotation=Quaternion.Euler(90f,0f,0f); go.transform.localScale=Vector3.one*scale; return r;
    }
}
public class ScreenShake : MonoBehaviour {
    public static ScreenShake Instance; float _amt; Vector3 _base;
    void Awake(){ Instance=this; _base=transform.position; }
    public void Shake(float a){ _amt=Mathf.Max(_amt,a); }
    void LateUpdate(){
        if(_amt>0.001f){ transform.position=_base+Random.insideUnitSphere*_amt*0.3f; _amt*=0.85f; }
        else transform.position=_base;
    }
}
public class Particle : MonoBehaviour {
    Vector3 _v; float _life;
    public static void Burst(Vector3 pos, Color c){
        for(int i=0;i<8;i++){ var go=new GameObject("Particle"); go.transform.position=pos;
            SpriteFactory.Add(go,c,0.25f,8); var p=go.AddComponent<Particle>();
            p._v=new Vector3(Random.Range(-3f,3f),0f,Random.Range(-3f,3f)); p._life=0.5f; }
    }
    void Update(){ transform.position+=_v*Time.deltaTime; _life-=Time.deltaTime; if(_life<=0f) Destroy(gameObject); }
}
public class Pickup : MonoBehaviour {
    void Awake(){ SpriteFactory.Add(gameObject,new Color(0.4f,1f,0.5f),0.6f,6); }
    void Update(){
        var pl=Player.Instance; if(pl==null) return;
        float d=Vector3.Distance(transform.position,pl.transform.position);
        if(d<pl.magnetRadius) transform.position=Vector3.MoveTowards(transform.position,pl.transform.position,8f*Time.deltaTime);
        if(d<0.7f){ pl.Heal(15f); GameManager.Instance?.AddScore(25); AudioManager.Instance?.Pickup(); Destroy(gameObject); }
    }
}
public class Projectile : MonoBehaviour {
    Vector2 _dir; float _speed,_damage,_life=2f; int _pierce; bool _friendly;
    public static void Spawn(Vector3 pos, Vector2 dir, float speed, float damage, int pierce, bool friendly){
        var go=new GameObject("Projectile"); go.transform.position=pos;
        SpriteFactory.Add(go,friendly?new Color(1f,0.9f,0.3f):new Color(1f,0.3f,0.3f),0.35f,9);
        var p=go.AddComponent<Projectile>(); p._dir=dir.normalized; p._speed=speed; p._damage=damage; p._pierce=pierce; p._friendly=friendly;
    }
    void Update(){
        if(GameManager.Instance==null||GameManager.Instance.state!=GameManager.State.Playing) return;
        transform.position+=new Vector3(_dir.x,0f,_dir.y)*_speed*Time.deltaTime;
        _life-=Time.deltaTime; if(_life<=0f){Destroy(gameObject);return;}
        if(_friendly){
            foreach(var e in FindObjectsOfType<Enemy>())
                if(Vector3.Distance(transform.position,e.transform.position)<0.8f){
                    e.TakeDamage(_damage);
                    if(_pierce>0)_pierce--; else {Destroy(gameObject);return;}
                }
        } else if(Player.Instance!=null && Vector3.Distance(transform.position,Player.Instance.transform.position)<0.7f){
            Player.Instance.TakeDamage(_damage); Destroy(gameObject);
        }
    }
}
public class Enemy : MonoBehaviour {
    EnemyType _type; float _hp,_speed,_damage=10f,_shoot,_t;
    public static void Spawn(EnemyType type, Vector2 pos, float hpScale, float speedScale){
        var go=new GameObject("Enemy_"+type); go.transform.position=new Vector3(pos.x,0f,pos.y);
        Color c=Color.red; float hp=30f,sp=2.2f,scale=1f;
        switch(type){
            case EnemyType.Dart: c=new Color(1f,0.5f,0f); hp=18f; sp=3.6f; scale=0.8f; break;
            case EnemyType.Weaver: c=new Color(0.8f,0.3f,1f); hp=26f; sp=2.8f; break;
            case EnemyType.Tank: c=new Color(0.6f,0.1f,0.1f); hp=110f; sp=1.3f; scale=1.7f; break;
            case EnemyType.Shooter: c=new Color(1f,0.2f,0.6f); hp=34f; sp=1.9f; break;
        }
        SpriteFactory.Add(go,c,scale,7);
        var e=go.AddComponent<Enemy>(); e._type=type; e._hp=hp*hpScale; e._speed=sp*speedScale;
        if(type==EnemyType.Tank)e._damage=20f;
    }
    void Update(){
        if(GameManager.Instance==null||GameManager.Instance.state!=GameManager.State.Playing||Player.Instance==null)return;
        _t+=Time.deltaTime;
        Vector3 to=Player.Instance.transform.position-transform.position; to.y=0f;
        float dist=to.magnitude; Vector3 dir=dist>0.01f?to/dist:Vector3.zero;
        if(_type==EnemyType.Weaver) dir+=new Vector3(-dir.z,0f,dir.x)*Mathf.Sin(_t*4f)*0.7f;
        if(_type!=EnemyType.Shooter||dist>6f) transform.position+=dir.normalized*_speed*Time.deltaTime;
        if(_type==EnemyType.Shooter){ _shoot-=Time.deltaTime;
            if(_shoot<=0f){_shoot=2.2f; Projectile.Spawn(transform.position,new Vector2(dir.x,dir.z),8f,10f,0,false);} }
        if(dist<0.9f){ Player.Instance.TakeDamage(_damage); Particle.Burst(transform.position,Color.red); Destroy(gameObject); }
    }
    public void TakeDamage(float amount){
        _hp-=amount;
        if(_hp<=0f){
            GameManager.Instance?.AddScore(100); GameManager.Instance?.AddKill();
            Particle.Burst(transform.position,new Color(1f,0.6f,0.2f));
            if(Random.value<0.18f){ var go=new GameObject("Pickup"); go.transform.position=transform.position; go.AddComponent<Pickup>(); }
            AudioManager.Instance?.Explosion(); Destroy(gameObject);
        }
    }
}
