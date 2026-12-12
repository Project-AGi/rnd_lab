using System.Collections.Generic;
using UnityEngine;

public class BeatDirector : MonoBehaviour
{
    public Game Game { get; set; }

    public float BeatInterval { get; private set; } = 0.6f;
    public int CurrentBeat { get; private set; }
    public float BeatPhase { get; private set; }

    private float beatTime;
    private int lastBeatIndex = -1;
    private AudioSource musicSource;
    private AudioSource sfxSource;
    private AudioClip musicClip;
    private AudioClip jumpGood;
    private AudioClip jumpBad;
    private AudioClip fragment;
    private AudioClip hit;
    private AudioClip gate;
    private AudioClip ui;
    private bool beatRunning;
    private float masterVolume = 1f;
    private float musicVolume = 0.7f;
    private float sfxVolume = 0.9f;
    private bool muted;

    void Awake()
    {
        musicSource = gameObject.AddComponent<AudioSource>();
        musicSource.loop = true;
        musicSource.playOnAwake = false;
        sfxSource = gameObject.AddComponent<AudioSource>();
        sfxSource.playOnAwake = false;

        GenerateSfx();
    }

    void Update()
    {
        if (Game == null || Game.state != Game.State.Playing) return;
        if (!beatRunning) return;

        beatTime += Time.deltaTime;
        int beatIndex = Mathf.FloorToInt(beatTime / BeatInterval);
        BeatPhase = (beatTime % BeatInterval) / BeatInterval;
        CurrentBeat = beatIndex;

        if (beatIndex != lastBeatIndex)
        {
            lastBeatIndex = beatIndex;
            OnBeat(beatIndex);
        }
    }

    void OnBeat(int beatIndex)
    {
        if (Game != null && Game.hud != null) Game.hud.PulseBeat();
    }

    public void StartMenuBeat()
    {
        beatRunning = false;
        if (musicSource != null) musicSource.Stop();
        SetBpmForLevel(-1);
        if (musicClip != null)
        {
            musicSource.clip = musicClip;
            musicSource.loop = true;
            musicSource.Play();
        }
        beatRunning = true;
        beatTime = 0f;
        lastBeatIndex = -1;
    }

    public void StartLevelBeat(int levelIndex)
    {
        SetBpmForLevel(levelIndex);
        beatTime = 0f;
        lastBeatIndex = -1;
        beatRunning = true;

        if (musicSource != null)
        {
            musicSource.Stop();
            musicSource.clip = musicClip;
            musicSource.loop = true;
            musicSource.Play();
        }
    }

    public void PauseBeat()
    {
        if (musicSource != null) musicSource.Pause();
    }

    public void ResumeBeat()
    {
        if (musicSource != null) musicSource.UnPause();
    }

    void SetBpmForLevel(int levelIndex)
    {
        int bpm = levelIndex < 0 ? 92 : 96 + levelIndex * 8;
        BeatInterval = 60f / bpm;
        musicClip = GenerateMusic(bpm);
    }

    public bool IsOnBeat(float tolerance)
    {
        float phase = BeatPhase;
        float nearest = Mathf.Min(phase, 1f - phase) * BeatInterval;
        return nearest <= tolerance;
    }

    public void ApplyVolumes(float master, float music, float sfx, bool isMuted)
    {
        masterVolume = master;
        musicVolume = music;
        sfxVolume = sfx;
        muted = isMuted;
        if (musicSource != null) musicSource.volume = muted ? 0f : masterVolume * musicVolume;
        if (sfxSource != null) sfxSource.volume = muted ? 0f : masterVolume * sfxVolume;
    }

    public void PlayJump(bool good)
    {
        PlaySfx(good ? jumpGood : jumpBad);
    }

    public void PlayFragment()
    {
        PlaySfx(fragment);
    }

    public void PlayHit()
    {
        PlaySfx(hit);
    }

    public void PlayGate()
    {
        PlaySfx(gate);
    }

    public void PlayUi()
    {
        PlaySfx(ui);
    }

    void PlaySfx(AudioClip clip)
    {
        if (sfxSource == null || clip == null) return;
        sfxSource.clip = clip;
        sfxSource.PlayOneShot(clip);
    }

    void GenerateSfx()
    {
        int sr = 44100;
        jumpGood = MakeToneClip("JumpGood", sr, 0.28f, new[] { 523.25f, 659.25f, 783.99f }, 0.18f);
        jumpBad = MakeToneClip("JumpBad", sr, 0.22f, new[] { 220f, 233f }, 0.12f);
        fragment = MakeToneClip("Fragment", sr, 0.35f, new[] { 880f, 1108.73f, 1318.51f }, 0.16f);
        hit = MakeNoiseClip("Hit", sr, 0.35f, 0.35f);
        gate = MakeToneClip("Gate", sr, 1.2f, new[] { 392f, 493.88f, 587.33f, 784f }, 0.35f);
        ui = MakeToneClip("Ui", sr, 0.08f, new[] { 660f }, 0.08f);
    }

    AudioClip GenerateMusic(int bpm)
    {
        int sr = 44100;
        float beatLen = 60f / bpm;
        int beats = 8;
        float length = beatLen * beats;
        int samples = Mathf.Max(1, Mathf.RoundToInt(length * sr));
        var clip = AudioClip.Create("HollowChordMusic", samples, 1, sr, false);
        var data = new float[samples];

        float[] bass = { 130.81f, 130.81f, 164.81f, 196f, 130.81f, 164.81f, 196f, 164.81f };
        float[] lead = { 523.25f, 0f, 659.25f, 0f, 783.99f, 0f, 659.25f, 0f };

        for (int i = 0; i < samples; i++)
        {
            float t = i / (float)sr;
            int beat = Mathf.Clamp(Mathf.FloorToInt(t / beatLen), 0, beats - 1);
            float beatT = t - beat * beatLen;
            float sample = 0f;

            sample += Mathf.Exp(-beatT * 9f) * Mathf.Sin(2f * Mathf.PI * bass[beat] * beatT) * 0.32f;
            sample += Mathf.Exp(-beatT * 22f) * Mathf.Sin(2f * Mathf.PI * bass[beat] * 2f * beatT) * 0.12f;

            if (lead[beat] > 0f)
            {
                sample += Mathf.Exp(-beatT * 7f) * Mathf.Sin(2f * Mathf.PI * lead[beat] * beatT) * 0.14f;
            }

            float hat = Mathf.Exp(-beatT * 30f) * (Random.value * 2f - 1f) * 0.035f;
            sample += hat;

            data[i] = Mathf.Clamp(sample, -1f, 1f);
        }

        clip.SetData(data, 0);
        return clip;
    }

    AudioClip MakeToneClip(string name, int sr, float seconds, float[] freqs, float gain)
    {
        int samples = Mathf.Max(1, Mathf.RoundToInt(seconds * sr));
        var clip = AudioClip.Create(name, samples, 1, sr, false);
        var data = new float[samples];
        for (int i = 0; i < samples; i++)
        {
            float t = i / (float)sr;
            float env = Mathf.Exp(-t * 6f) * Mathf.Min(1f, t * 40f);
            float s = 0f;
            for (int j = 0; j < freqs.Length; j++)
            {
                s += Mathf.Sin(2f * Mathf.PI * freqs[j] * t) / (j + 1f);
            }
            data[i] = s * env * gain;
        }
        clip.SetData(data, 0);
        return clip;
    }

    AudioClip MakeNoiseClip(string name, int sr, float seconds, float gain)
    {
        int samples = Mathf.Max(1, Mathf.RoundToInt(seconds * sr));
        var clip = AudioClip.Create(name, samples, 1, sr, false);
        var data = new float[samples];
        for (int i = 0; i < samples; i++)
        {
            float t = i / (float)sr;
            float env = Mathf.Exp(-t * 12f) * Mathf.Min(1f, t * 120f);
            data[i] = (Random.value * 2f - 1f) * env * gain;
        }
        clip.SetData(data, 0);
        return clip;
    }
}
