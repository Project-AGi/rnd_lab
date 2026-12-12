using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.UI;

public class Game : MonoBehaviour
{
    public enum State { Boot, Menu, Playing, Paused, LevelComplete, GameOver, Victory }
    public enum Difficulty { Gentle, Standard, Vivid }

    [Serializable]
    public class SaveData
    {
        public float masterVolume = 1f;
        public float musicVolume = 0.7f;
        public float sfxVolume = 0.9f;
        public int difficulty = 1;
        public int highScore = 0;
        public int bestLevel = 0;
    }

    public static Game Instance { get; private set; }

    public State state = State.Menu;
    public int score = 0;
    public int combo = 0;
    public int integrity = 3;
    public int levelIndex = 0;
    public int fragments = 0;
    public float levelTime = 0f;
    public SaveData save = new SaveData();

    public Player player;
    public BeatDirector beatDirector;
    public LevelBuilder levelBuilder;
    public HUD hud;

    public float speedMultiplier = 1f;
    public float beatTolerance = 0.12f;
    public int levelCount = 5;

    private float respawnTime;
    private Vector3 lastCheckpoint;
    private bool checkpointUsed;
    private bool jumpHeld;
    private bool jumpBuffered;
    private float jumpBufferTime;
    private bool levelCompleteHandled;
    private bool gameOverHandled;
    private float stateTime;
    private int menuSelection = 1;
    private int pauseSelection = 0;
    private int difficultySelection = 1;
    private bool muted;
    private float lastHighScore;

    public static void Bootstrap()
    {
        if (Instance != null) return;
        var go = new GameObject("Game");
        Instance = go.AddComponent<Game>();
    }

    void Awake()
    {
        if (Instance == null) Instance = this;
        else if (Instance != this) { Destroy(gameObject); return; }

        LoadSave();
        ApplyVolumes();
        SetupDifficulty();

        if (player == null) player = GetComponentInChildren<Player>(true);
        if (beatDirector == null) beatDirector = GetComponentInChildren<BeatDirector>(true);
        if (levelBuilder == null) levelBuilder = GetComponentInChildren<LevelBuilder>(true);
        if (hud == null) hud = GetComponentInChildren<HUD>(true);

        if (player == null) CreateDefaultPlayer();
        if (hud == null) CreateDefaultHUD();

        if (player != null) player.Game = this;
        if (beatDirector != null) beatDirector.Game = this;
        if (hud != null) hud.Game = this;

        lastCheckpoint = player != null ? player.transform.position : Vector3.zero;
        state = State.Menu;
        stateTime = 0f;
        if (hud != null) hud.Refresh();
        if (beatDirector != null) beatDirector.StartMenuBeat();
    }

    void CreateDefaultPlayer()
    {
        var go = new GameObject("Player");
        go.transform.SetParent(transform, false);
        go.transform.position = new Vector3(-8f, 1.2f, 0f);
        var rb = go.AddComponent<Rigidbody>();
        rb.mass = 1f;
        rb.constraints = RigidbodyConstraints.FreezeRotation;
        rb.drag = 0f;
        rb.angularDrag = 0.5f;
        var col = go.AddComponent<CapsuleCollider>();
        col.center = new Vector3(0f, 0f, 0f);
        col.radius = 0.35f;
        col.height = 1.2f;
        player = go.AddComponent<Player>();
    }

    void CreateDefaultHUD()
    {
        var go = new GameObject("HUD");
        go.transform.SetParent(transform, false);
        hud = go.AddComponent<HUD>();
    }

    void OnDestroy()
    {
        if (Instance == this) Instance = null;
    }

    void Update()
    {
        stateTime += Time.deltaTime;
        HandleGlobalInput();

        switch (state)
        {
            case State.Menu:
                UpdateMenu();
                break;
            case State.Playing:
                UpdatePlaying();
                break;
            case State.Paused:
                UpdatePaused();
                break;
            case State.LevelComplete:
                UpdateLevelComplete();
                break;
            case State.GameOver:
                UpdateGameOver();
                break;
            case State.Victory:
                UpdateVictory();
                break;
        }

        if (hud != null) hud.Refresh();
    }

    void HandleGlobalInput()
    {
        if (Input.GetKeyDown(KeyCode.M))
        {
            muted = !muted;
            ApplyVolumes();
        }

        if (Input.GetKeyDown(KeyCode.Escape) || Input.GetKeyDown(KeyCode.P))
        {
            if (state == State.Playing) SetState(State.Paused);
            else if (state == State.Paused) SetState(State.Playing);
        }
    }

    void UpdateMenu()
    {
        if (Input.GetKeyDown(KeyCode.LeftArrow) || Input.GetKeyDown(KeyCode.A)) menuSelection = (menuSelection + 1) % 3;
        if (Input.GetKeyDown(KeyCode.RightArrow) || Input.GetKeyDown(KeyCode.D)) menuSelection = (menuSelection + 2) % 3;

        if (Input.GetKeyDown(KeyCode.UpArrow) || Input.GetKeyDown(KeyCode.W))
        {
            if (menuSelection == 0) ChangeDifficulty(-1);
        }
        if (Input.GetKeyDown(KeyCode.DownArrow) || Input.GetKeyDown(KeyCode.S))
        {
            if (menuSelection == 0) ChangeDifficulty(1);
        }

        if (Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.Enter) || Input.GetMouseButtonDown(0))
        {
            if (menuSelection == 2) StartGame();
            else if (menuSelection == 0) ChangeDifficulty(1);
        }

        if (Input.GetKeyDown(KeyCode.Backspace) && menuSelection == 0)
        {
            ChangeDifficulty(-1);
        }
    }

    void ChangeDifficulty(int dir)
    {
        difficultySelection = Mathf.Clamp(difficultySelection + dir, 0, 2);
        save.difficulty = difficultySelection;
        SetupDifficulty();
        Save();
    }

    void UpdatePlaying()
    {
        levelTime += Time.deltaTime;

        if (player == null) return;

        bool jumpPressed = Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.UpArrow) || Input.GetKeyDown(KeyCode.W) || Input.GetMouseButtonDown(0);
        if (Input.touchSupported && Input.touchCount > 0)
        {
            var touch = Input.GetTouch(0);
            if (touch.phase == TouchPhase.Began) jumpPressed = true;
        }

        if (jumpPressed)
        {
            jumpBuffered = true;
            jumpBufferTime = 0.14f;
        }

        if (jumpBuffered)
        {
            jumpBufferTime -= Time.deltaTime;
            if (player.Grounded)
            {
                player.Jump();
                jumpBuffered = false;
            }
            else if (jumpBufferTime <= 0f) jumpBuffered = false;
        }

        if (Input.GetKeyDown(KeyCode.R)) RestartLevel();

        if (player.transform.position.y < -8f)
        {
            LoseIntegrity("fall");
        }

        if (levelBuilder != null && levelBuilder.GateTrigger != null && levelBuilder.GateTrigger.IsPlayerInside() && !levelCompleteHandled)
        {
            CompleteLevel();
        }

        if (integrity <= 0 && !gameOverHandled)
        {
            SetState(State.GameOver);
        }
    }

    void UpdatePaused()
    {
        if (Input.GetKeyDown(KeyCode.UpArrow) || Input.GetKeyDown(KeyCode.W)) pauseSelection = (pauseSelection + 3) % 4;
        if (Input.GetKeyDown(KeyCode.DownArrow) || Input.GetKeyDown(KeyCode.S)) pauseSelection = (pauseSelection + 1) % 4;

        if (Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.Enter) || Input.GetMouseButtonDown(0))
        {
            switch (pauseSelection)
            {
                case 0: SetState(State.Playing); break;
                case 1: RestartLevel(); break;
                case 2: ToggleMute(); break;
                case 3: SetState(State.Menu); break;
            }
        }
    }

    void UpdateLevelComplete()
    {
        if (stateTime > 1.4f)
        {
            levelIndex++;
            if (levelIndex >= levelCount)
            {
                SetState(State.Victory);
            }
            else
            {
                LoadLevel();
                SetState(State.Playing);
            }
        }
    }

    void UpdateGameOver()
    {
        if (stateTime > 1.2f)
        {
            SetState(State.Menu);
        }
    }

    void UpdateVictory()
    {
        if (stateTime > 2.0f)
        {
            SetState(State.Menu);
        }
    }

    void SetState(State s)
    {
        state = s;
        stateTime = 0f;
        jumpBuffered = false;
        levelCompleteHandled = false;
        gameOverHandled = false;

        if (hud != null) hud.Refresh();

        switch (s)
        {
            case State.Menu:
                if (beatDirector != null) beatDirector.StartMenuBeat();
                break;
            case State.Playing:
                if (beatDirector != null) beatDirector.StartLevelBeat(levelIndex);
                break;
            case State.Paused:
                if (beatDirector != null) beatDirector.PauseBeat();
                break;
        }
    }

    public void StartGame()
    {
        score = 0;
        combo = 0;
        integrity = 3;
        fragments = 0;
        levelIndex = 0;
        levelTime = 0f;
        LoadLevel();
        SetState(State.Playing);
    }

    public void RestartLevel()
    {
        integrity = Math.Max(integrity, 1);
        combo = 0;
        levelTime = 0f;
        LoadLevel();
        SetState(State.Playing);
    }

    public void LoadLevel()
    {
        if (levelBuilder != null)
        {
            levelBuilder.BuildLevel(levelIndex, difficultySelection, save.highScore);
        }

        if (player != null)
        {
            player.Reset();
            player.transform.position = levelBuilder != null ? levelBuilder.StartPosition : new Vector3(-8f, 1.2f, 0f);
            player.velocity = Vector3.zero;
        }

        lastCheckpoint = player != null ? player.transform.position : Vector3.zero;
        checkpointUsed = false;

        if (hud != null) hud.Refresh();
    }

    public void RegisterCheckpoint(Vector3 position)
    {
        if (position.x > lastCheckpoint.x + 2f)
        {
            lastCheckpoint = position;
            checkpointUsed = false;
        }
    }

    public void AddScore(int amount)
    {
        score += amount;
        if (score > save.highScore)
        {
            save.highScore = score;
            lastHighScore = score;
        }
    }

    public void AddFragment()
    {
        fragments++;
        AddScore(25);
    }

    public void AddBeatBonus()
    {
        combo++;
        int bonus = 10 + Mathf.Min(combo, 20);
        AddScore(bonus);
    }

    public void BreakCombo()
    {
        combo = 0;
    }

    public void LoseIntegrity(string reason)
    {
        integrity--;
        combo = 0;
        if (beatDirector != null) beatDirector.PlayHit();

        if (integrity <= 0)
        {
            Save();
            return;
        }

        if (player != null)
        {
            player.transform.position = lastCheckpoint + new Vector3(0f, 0.5f, 0f);
            player.velocity = Vector3.zero;
            player.GiveInvulnerability(1.3f);
        }
    }

    public void CompleteLevel()
    {
        levelCompleteHandled = true;
        int bonus = 250 + levelIndex * 100;
        AddScore(bonus);
        if (levelIndex + 1 > save.bestLevel) save.bestLevel = levelIndex + 1;
        Save();
        if (beatDirector != null) beatDirector.PlayGate();
        SetState(State.LevelComplete);
    }

    public void SetupDifficulty()
    {
        difficultySelection = Mathf.Clamp(save.difficulty, 0, 2);
        switch (difficultySelection)
        {
            case 0:
                speedMultiplier = 0.85f;
                beatTolerance = 0.16f;
                break;
            case 1:
                speedMultiplier = 1f;
                beatTolerance = 0.12f;
                break;
            default:
                speedMultiplier = 1.18f;
                beatTolerance = 0.085f;
                break;
        }
    }

    public void SetMasterVolume(float v) { save.masterVolume = Mathf.Clamp01(v); ApplyVolumes(); Save(); }
    public void SetMusicVolume(float v) { save.musicVolume = Mathf.Clamp01(v); ApplyVolumes(); Save(); }
    public void SetSfxVolume(float v) { save.sfxVolume = Mathf.Clamp01(v); ApplyVolumes(); Save(); }
    public void ToggleMute() { muted = !muted; ApplyVolumes(); }
    public bool IsMuted() { return muted; }

    void ApplyVolumes()
    {
        if (beatDirector != null) beatDirector.ApplyVolumes(save.masterVolume, save.musicVolume, save.sfxVolume, muted);
    }

    void LoadSave()
    {
        string path = SavePath();
        if (File.Exists(path))
        {
            try
            {
                string json = File.ReadAllText(path);
                save = JsonUtility.FromJson<SaveData>(json);
            }
            catch { save = new SaveData(); }
        }
    }

    public void Save()
    {
        try
        {
            string path = SavePath();
            string dir = Path.GetDirectoryName(path);
            if (!Directory.Exists(dir)) Directory.CreateDirectory(dir);
            File.WriteAllText(path, JsonUtility.ToJson(save));
        }
        catch { }
    }

    static string SavePath() => Path.Combine(Application.persistentDataPath, "hollow_chord_save.json");

    public int GetDifficultyIndex() => difficultySelection;
    public string GetDifficultyName() => difficultySelection == 0 ? "Gentle" : difficultySelection == 1 ? "Standard" : "Vivid";
    public int GetMenuSelection() => menuSelection;
    public int GetPauseSelection() => pauseSelection;
    public float GetStateTime() => stateTime;

    public void RefreshMenuAfterBuild()
    {
        state = State.Menu;
        stateTime = 0f;
        if (hud != null) hud.Refresh();
        if (beatDirector != null) beatDirector.StartMenuBeat();
    }
}
