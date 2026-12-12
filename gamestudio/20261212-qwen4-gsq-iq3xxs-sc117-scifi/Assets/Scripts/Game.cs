using System.Collections.Generic;
using UnityEngine;

namespace Slagfall
{
    public class Game : MonoBehaviour
    {
        public enum GameState { Boot, Exploration, Dialogue, Menu, Battle, Shop, Inn, GameOver, Win }

        public GameObject World;
        public static Game Instance;
        public PlayerController Player;
        public CameraController Cam;
        public Party Party;
        public Inventory Inv;
        public Quest Quest;
        public Hud HudUI;
        public Battle BattleScript;

        public GameState State = GameState.Boot;
        public float PlayTime;
        public float EncounterTimer;
        public bool RandomEncounters = true;
        public GameObject BattleArena;
        public GameObject BattleCameraRig;
        public bool WinShown;
        public bool DefeatShown;
        public string LocationName;

        public static GameState ExploreState { get { return GameState.Exploration; } }

        void Awake() { Init(); }
        public void Init()
        {
            if (Instance != null && Instance != this) { Destroy(this); return; }
            Instance = this;
            Db.Init();
            Sfx.Init(gameObject);

            if (World == null) World = BuildFallbackWorld();

            Player = FindObjectOfType<PlayerController>();
            if (Player == null) Player = CreatePlayer();

            var existing = GameObject.Find("GameCamera");
            if (existing != null) DestroyImmediate(existing);
            var camGo = new GameObject("GameCamera");
            Cam = camGo.AddComponent<CameraController>();
            Cam.Target = Player.transform;
            var cam = camGo.AddComponent<Camera>();
            camGo.AddComponent<AudioListener>();
            cam.nearClipPlane = 0.2f;
            cam.farClipPlane = 400f;
            cam.fieldOfView = 55f;
            cam.tag = "MainCamera";
            camGo.transform.position = Player.transform.position + new Vector3(0f, 9f, -13f);

            Party = new Party();
            Party.Init();
            Inv = new Inventory();
            Inv.Init();
            Quest = new Quest();
            Quest.Init();

            BattleArena = FindBattleArena();
            BattleScript = GetComponent<Battle>() ?? gameObject.AddComponent<Battle>();
            HudUI = GetComponent<Hud>() ?? gameObject.AddComponent<Hud>();

            State = GameState.Exploration;
            LoadGame();
            Quest.Evaluate();
            UpdateLocation();
            Debug.Log("Slagfall runtime ready. Party: " + Party.Members.Count);
        }

        GameObject BuildFallbackWorld()
        {
            var w = new GameObject("World");
            var ground = GameObject.CreatePrimitive(PrimitiveType.Cube);
            ground.name = "Ground";
            ground.transform.SetParent(w.transform);
            ground.transform.position = new Vector3(0f, -0.5f, 0f);
            ground.transform.localScale = new Vector3(120f, 1f, 120f);
            ground.GetComponent<MeshRenderer>().sharedMaterial = Mat.Floor("ground", new Color(0.18f, 0.17f, 0.16f), new Color(0.1f, 0.09f, 0.09f));
            var col = ground.AddComponent<BoxCollider>();
            col.isTrigger = true;
            return w;
        }

        PlayerController CreatePlayer()
        {
            var go = new GameObject("Player");
            go.transform.position = new Vector3(-25f, 1f, 15f);
            var body = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            body.name = "Body";
            body.transform.SetParent(go.transform);
            body.transform.localScale = new Vector3(0.8f, 1.2f, 0.8f);
            body.GetComponent<MeshRenderer>().sharedMaterial = Mat.Paint("player", new Color(0.6f, 0.4f, 0.2f));
            var pc = go.AddComponent<PlayerController>();
            pc.Init();
            pc.Cam = Cam;
            return pc;
        }

        GameObject FindBattleArena()
        {
            var all = Resources.FindObjectsOfTypeAll<GameObject>();
            for (int i = 0; i < all.Length; i++)
            {
                if (all[i] != null && all[i].name == "BattleArena") return all[i];
            }
            return null;
        }

        public void LoadGame()
        {
            var s = Save.Read();
            if (s == null) return;
            Party.Load(s);
            Inv.Load(s);
            Quest.Load(s);
            if (Player != null) Player.transform.position = s.pos;
            PlayTime = s.playtime;
            if (Cam != null) Cam.Snap();
        }

        public void SaveGame()
        {
            var s = new SaveState();
            s.version = 4;
            if (Player != null) s.pos = Player.transform.position;
            s.credits = Inv.Credits;
            s.quest = Quest.Stage;
            s.cores = Quest.CoresCollected;
            s.bossDown = Quest.BossDown;
            s.sentinelDown = Quest.SentinelDown;
            s.playtime = PlayTime;
            s.party = Party.ToSave();
            s.inv = Inv.ToSave();
            s.takenPickups = Inv.TakenPickups;
            s.musicCue = "slagfall-theme";
            Save.Write(s);
        }

        void Update()
        {
            if (State == GameState.Exploration || State == GameState.Menu)
            {
                PlayTime += Time.deltaTime;
                if (State == GameState.Exploration)
                {
                    UpdateLocation();
                    TickEncounters(Time.deltaTime);
                }
            }

            if (Input.GetKeyDown(KeyCode.Tab) || Input.GetKeyDown(KeyCode.Escape) || Input.GetKeyDown(KeyCode.I))
            {
                ToggleMenu();
                return;
            }

            if (State == GameState.Menu)
            {
                MenuUi.HandleInput();
            }
            else if (State == GameState.Exploration && Input.GetKeyDown(KeyCode.Q))
            {
                MenuUi.Open();
                MenuUi.Tab = MenuTab.Items;
            }
        }

        public void ToggleMenu()
        {
            if (State == GameState.Menu) { State = GameState.Exploration; Sfx.Play("ui"); }
            else if (State == GameState.Exploration) { MenuUi.Open(); State = GameState.Menu; Sfx.Play("blip"); }
        }

        void UpdateLocation()
        {
            if (Player == null) return;
            Vector3 p = Player.transform.position;
            string loc;
            if (p.x > 12f && p.z < -6f) loc = "Vharn Reactor";
            else if (p.z < -12f) loc = "Slagmarch Slums";
            else loc = "Kettle Ward";
            if (loc != LocationName)
            {
                LocationName = loc;
                if (HudUI != null) HudUI.LocationFlash = 2.5f;
            }
        }

        void TickEncounters(float dt)
        {
            if (!RandomEncounters) return;
            if (Player == null) return;
            Vector3 p = Player.transform.position;
            float distSlums = Vector3.Distance(p, new Vector3(-10f, 1f, -30f));
            float distFactory = Vector3.Distance(p, new Vector3(30f, 1f, -20f));
            bool inDanger = distSlums < 34f || distFactory < 26f;
            if (!inDanger) { EncounterTimer = 0f; return; }
            EncounterTimer += dt;
            float chance = 0.16f * dt;
            if (EncounterTimer > 2.5f && Random.value < chance)
            {
                EncounterTimer = 0f;
                StartRandomBattle();
            }
        }

        public void StartRandomBattle()
        {
            var list = new List<string>();
            Vector3 p = Player != null ? Player.transform.position : Vector3.zero;
            float distSlums = Vector3.Distance(p, new Vector3(-10f, 1f, -30f));
            if (distSlums < 34f)
            {
                int n = Random.Range(1, 3);
                for (int i = 0; i < n; i++) list.Add(Random.value < 0.55f ? "scrapper" : "drone");
            }
            else
            {
                int n = Random.Range(1, 3);
                for (int i = 0; i < n; i++) list.Add(Random.value < 0.5f ? "drone" : "hulk");
            }
            StartBattle(list, false);
        }

        public void StartBattle(List<string> enemyIds, bool isBoss)
        {
            if (BattleScript == null) BattleScript = GetComponent<Battle>();
            if (BattleScript == null) BattleScript = gameObject.AddComponent<Battle>();
            State = GameState.Battle;
            if (Player != null) Player.enabled = false;
            BattleScript.StartBattle(enemyIds, isBoss);
        }

        public void EndBattle(bool won)
        {
            if (BattleScript != null) BattleScript.Teardown();
            if (Player != null) Player.enabled = true;
            State = GameState.Exploration;
            EncounterTimer = 0f;
            if (won) Quest.OnBattleWon();
            Quest.Evaluate();
            UpdateLocation();
        }

        public void Respawn()
        {
            if (Player != null) Player.transform.position = new Vector3(-22f, 1f, 15f);
            Party.FullHeal();
            if (Cam != null) Cam.Snap();
            State = GameState.Exploration;
            DefeatShown = false;
            EncounterTimer = 0f;
        }

        public void OnGUI()
        {
            if (HudUI != null) HudUI.Draw();
            if (BattleScript != null && State == GameState.Battle) BattleScript.OnGUI();
        }
    }
}
