using UnityEngine;

/// <summary>Procedural audio synthesis: all SFX generated in code, no external assets.</summary>
public static class AudioSynth
{
    static AudioClip _shoot, _hit, _explosion, _pickup, _wave, _gameOver, _upgrade, _hurt, _click;

    static AudioClip MakeClip(string name, float dur, float f0, float f1, float vol, bool noise = false)
    {
        int rate = 22050;
        int n = Mathf.Max(1, Mathf.RoundToInt(dur * rate));
        float[] s = new float[n];
        for (int i = 0; i < n; i++)
        {
            float t = i / (float)rate;
            float k = t / dur;
            float f = Mathf.Lerp(f0, f1, k);
            float env = Mathf.Clamp01(1f - k);
            float v;
            if (noise) v = (Random.value * 2f - 1f) * env;
            else v = Mathf.Sin(2f * Mathf.PI * f * t) * env;
            s[i] = v * vol;
        }
        var clip = AudioClip.Create(name, n, 1, rate, false);
        clip.SetData(s, 0);
        return clip;
    }

    public static AudioClip Shoot() { if (_shoot == null) _shoot = MakeClip("shoot", 0.09f, 620f, 180f, 0.22f); return _shoot; }
    public static AudioClip Hit() { if (_hit == null) _hit = MakeClip("hit", 0.06f, 300f, 90f, 0.25f); return _hit; }
    public static AudioClip Explosion() { if (_explosion == null) _explosion = MakeClip("explosion", 0.35f, 140f, 40f, 0.45f, true); return _explosion; }
    public static AudioClip Pickup() { if (_pickup == null) _pickup = MakeClip("pickup", 0.16f, 520f, 980f, 0.3f); return _pickup; }
    public static AudioClip Wave() { if (_wave == null) _wave = MakeClip("wave", 0.5f, 220f, 660f, 0.3f); return _wave; }
    public static AudioClip GameOver() { if (_gameOver == null) _gameOver = MakeClip("gameover", 0.9f, 330f, 55f, 0.4f); return _gameOver; }
    public static AudioClip Upgrade() { if (_upgrade == null) _upgrade = MakeClip("upgrade", 0.22f, 440f, 1320f, 0.32f); return _upgrade; }
    public static AudioClip Hurt() { if (_hurt == null) _hurt = MakeClip("hurt", 0.14f, 180f, 70f, 0.4f); return _hurt; }
    public static AudioClip Click() { if (_click == null) _click = MakeClip("click", 0.05f, 800f, 500f, 0.2f); return _click; }
}

/// <summary>Plays procedural SFX with a master volume setting.</summary>
public class AudioManager : MonoBehaviour
{
    public static AudioManager Instance;
    AudioSource _src;
    float _volume = 0.8f;

    void Awake()
    {
        Instance = this;
        _src = gameObject.AddComponent<AudioSource>();
        _src.playOnAwake = false;
        _src.spatialBlend = 0f;
    }

    public void SetVolume(float v) { _volume = Mathf.Clamp01(v); }

    public void Play(AudioClip clip, float vol = 1f)
    {
        if (clip == null) return;
        _src.PlayOneShot(clip, _volume * vol);
    }

    public void Shoot() => Play(AudioSynth.Shoot(), 0.6f);
    public void Hit() => Play(AudioSynth.Hit(), 0.8f);
    public void Explosion() => Play(AudioSynth.Explosion(), 1f);
    public void Pickup() => Play(AudioSynth.Pickup(), 0.9f);
    public void Wave() => Play(AudioSynth.Wave(), 1f);
    public void GameOver() => Play(AudioSynth.GameOver(), 1f);
    public void Upgrade() => Play(AudioSynth.Upgrade(), 1f);
    public void Hurt() => Play(AudioSynth.Hurt(), 1f);
    public void Click() => Play(AudioSynth.Click(), 0.8f);
}
