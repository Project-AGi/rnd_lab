using UnityEngine;
using System.Collections.Generic;

/// <summary>
/// Core game state machine: Menu -> Playing -> Paused -> Upgrade -> GameOver/Victory.
/// Owns waves, score, settings (volume/difficulty) persisted via PlayerPrefs.
/// </summary>
public class GameManager : MonoBehaviour
{
    public enum State { Menu, Playing, Paused, Upgrade, GameOver, Victory }

    public static GameManager Instance;

    public State state = State.Menu;
    public int wave = 0;
    public int score = 0;
    public int kills = 0;
    public float elapsed = 0f;
    public int highScore = 0;
    public int highWave = 0;
    public Difficulty difficulty = Difficulty.Normal;
    public float volume = 0.8f;
    public bool settingsDirty = false;

    public static readonly int MAX_WAVE = 12;

    public enum Difficulty { Easy, Normal, Hard }

    // Upgrade pool
    public static readonly string[] UpgradeNames = {
        "Damage Boost", "Rapid Fire", "Swift Servos", "Reinforced Plating",
        "Twin Shot", "Magnet Core", "Piercing Rounds", "Overcharge"
    };
    public static readonly string[] UpgradeDescs = {
        "+40% bullet damage", "+30% fire rate", "+20% move speed", "+30 max HP & heal 30",
        "+1 bullet per shot", "+60% pickup magnet radius", "Bullets pierce +1 enemy", "+25% damage & +15% fire rate"
    };

    public List<int> pendingUpgrades = new List<int>();

    void Awake()
    {
        Instance = this;
        LoadSettings();
    }

    void Start()
    {
        // Ensure audio manager exists
        if (AudioManager.Instance == null)
        {
            var go = new GameObject("AudioManager");
            go.AddComponent<AudioManager>();
        }
        AudioManager.Instance.SetVolume(volume);
        if (GetComponent<Hud>() == null) gameObject.AddComponent<Hud>();
        if (Camera.main != null && Camera.main.GetComponent<ScreenShake>() == null) Camera.main.gameObject.AddComponent<ScreenShake>();
        EnterMenu();
    }

    // ---------- Settings persistence ----------
    const string K_VOL = "nd_volume";
    const string K_DIFF = "nd_difficulty";
    const string K_HI = "nd_highscore";
    const string K_HIW = "nd_highwave";

    public void LoadSettings()
    {
        volume = PlayerPrefs.GetFloat(K_VOL, 0.8f);
        difficulty = (Difficulty)PlayerPrefs.GetInt(K_DIFF, (int)Difficulty.Normal);
        highScore = PlayerPrefs.GetInt(K_HI, 0);
        highWave = PlayerPrefs.GetInt(K_HIW, 0);
    }

    public void SaveSettings()
    {
        PlayerPrefs.SetFloat(K_VOL, volume);
        PlayerPrefs.SetInt(K_DIFF, (int)difficulty);
        PlayerPrefs.SetInt(K_HI, highScore);
        PlayerPrefs.SetInt(K_HIW, highWave);
        PlayerPrefs.Save();
    }

    public void SetVolume(float v)
    {
        volume = Mathf.Clamp01(v);
        AudioManager.Instance?.SetVolume(volume);
        SaveSettings();
    }

    public void SetDifficulty(Difficulty d)
    {
        difficulty = d;
        SaveSettings();
    }

    // ---------- State transitions ----------
    public void EnterMenu()
    {
        state = State.Menu;
        ClearEntities();
        if (Player.Instance != null) Destroy(Player.Instance.gameObject);
        Player.Instance = null;
    }

    public void StartGame()
    {
        SaveSettings();
        score = 0; kills = 0; wave = 0; elapsed = 0f;
        ClearEntities();
        if (Player.Instance != null) Destroy(Player.Instance.gameObject);
        Player.Spawn(this);
        state = State.Playing;
        StartWave(1);
        AudioManager.Instance?.Wave();
    }

    public void Pause()
    {
        if (state != State.Playing) return;
        state = State.Paused;
        AudioManager.Instance?.Click();
    }

    public void Resume()
    {
        if (state != State.Paused) return;
        state = State.Playing;
        AudioManager.Instance?.Click();
    }

    public void Restart()
    {
        AudioManager.Instance?.Click();
        StartGame();
    }

    public void QuitToMenu()
    {
        AudioManager.Instance?.Click();
        EnterMenu();
    }

    public void GameOver()
    {
        state = State.GameOver;
        AudioManager.Instance?.GameOver();
        if (score > highScore) highScore = score;
        if (wave > highWave) highWave = wave;
        SaveSettings();
        ClearEntities();
        if (Player.Instance != null) Destroy(Player.Instance.gameObject);
        Player.Instance = null;
    }

    public void Victory()
    {
        state = State.Victory;
        AudioManager.Instance?.Upgrade();
        if (score > highScore) highScore = score;
        if (wave > highWave) highWave = wave;
        SaveSettings();
        ClearEntities();
        if (Player.Instance != null) Destroy(Player.Instance.gameObject);
        Player.Instance = null;
    }

    // ---------- Waves ----------
    public void StartWave(int n)
    {
        wave = n;
        elapsed = 0f;
        SpawnWave(n);
        AudioManager.Instance?.Wave();
    }

    public void OnWaveCleared()
    {
        if (wave >= MAX_WAVE)
        {
            Victory();
            return;
        }
        score += 50 * wave;
        // Build upgrade choices
        pendingUpgrades.Clear();
        var pool = new List<int>();
        for (int i = 0; i < UpgradeNames.Length; i++) pool.Add(i);
        for (int k = 0; k < 3; k++)
        {
            int idx = pool[Random.Range(0, pool.Count)];
            pendingUpgrades.Add(idx);
            pool.Remove(idx);
        }
        state = State.Upgrade;
        AudioManager.Instance?.Upgrade();
    }

    public void ChooseUpgrade(int index)
    {
        if (state != State.Upgrade) return;
        Player.Instance?.ApplyUpgrade(pendingUpgrades[index]);
        AudioManager.Instance?.Upgrade();
        state = State.Playing;
        StartWave(wave + 1);
    }

    public void AddScore(int pts)
    {
        score += pts;
    }

    public void AddKill()
    {
        kills++;
    }

    public void ClearEntities()
    {
        foreach (var e in FindObjectsOfType<Enemy>()) Destroy(e.gameObject);
        foreach (var p in FindObjectsOfType<Projectile>()) Destroy(p.gameObject);
        foreach (var pk in FindObjectsOfType<Pickup>()) Destroy(pk.gameObject);
        foreach (var pt in FindObjectsOfType<Particle>()) Destroy(pt.gameObject);
    }

    // ---------- Difficulty scaling ----------
    public float DiffHp()
    {
        switch (difficulty)
        {
            case Difficulty.Easy: return 0.75f;
            case Difficulty.Hard: return 1.35f;
            default: return 1f;
        }
    }
    public float DiffSpeed()
    {
        switch (difficulty)
        {
            case Difficulty.Easy: return 0.85f;
            case Difficulty.Hard: return 1.2f;
            default: return 1f;
        }
    }
    public float DiffDamage()
    {
        switch (difficulty)
        {
            case Difficulty.Easy: return 0.7f;
            case Difficulty.Hard: return 1.3f;
            default: return 1f;
        }
    }

    // ---------- Spawning ----------
    void SpawnWave(int n)
    {
        int count = 6 + n * 3;
        float hpScale = DiffHp() * (1f + (n - 1) * 0.18f);
        float speedScale = DiffSpeed() * (1f + (n - 1) * 0.05f);

        for (int i = 0; i < count; i++)
        {
            EnemyType type = PickEnemyType(n, i);
            Vector2 pos = SpawnPosition();
            Enemy.Spawn(type, pos, hpScale, speedScale);
        }
    }

    EnemyType PickEnemyType(int wave, int idx)
    {
        // Weighted by wave
        float chaser = 1f;
        float dart = wave >= 2 ? 0.7f : 0f;
        float weaver = wave >= 3 ? 0.6f : 0f;
        float tank = wave >= 4 ? 0.5f : 0f;
        float shooter = wave >= 5 ? 0.45f : 0f;
        float total = chaser + dart + weaver + tank + shooter;
        float r = Random.value * total;
        if (r < chaser) return EnemyType.Chaser;
        r -= chaser;
        if (r < dart) return EnemyType.Dart;
        r -= dart;
        if (r < weaver) return EnemyType.Weaver;
        r -= weaver;
        if (r < tank) return EnemyType.Tank;
        return EnemyType.Shooter;
    }

    Vector2 SpawnPosition()
    {
        // Spawn on arena edge
        float half = 11f;
        float side = Random.Range(0f, 4f);
        float t = Random.Range(-half, half);
        if (side < 1f) return new Vector2(t, half);
        if (side < 2f) return new Vector2(t, -half);
        if (side < 3f) return new Vector2(half, t);
        return new Vector2(-half, t);
    }

    void Update()
    {
        if (state != State.Playing) return;
        elapsed += Time.deltaTime;

        // Wave cleared check
        int remaining = FindObjectsOfType<Enemy>().Length;
        if (remaining == 0)
        {
            OnWaveCleared();
        }
    }
}

public enum EnemyType { Chaser, Dart, Weaver, Tank, Shooter }
