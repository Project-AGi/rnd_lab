using UnityEngine;
using UnityEngine.UI;

public class HUD : MonoBehaviour
{
    public Game Game { get; set; }

    private Canvas canvas;
    private Text scoreText;
    private Text comboText;
    private Text levelText;
    private Text fragmentText;
    private Text integrityText;
    private Text stateText;
    private Text stateSubText;
    private Image beatPulse;
    private float pulseTime;

    void Awake()
    {
        CreateCanvas();
    }

    void CreateCanvas()
    {
        var canvasGo = new GameObject("Canvas");
        canvasGo.transform.SetParent(transform, false);
        canvas = canvasGo.AddComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        canvasGo.AddComponent<CanvasScaler>();
        canvasGo.AddComponent<GraphicRaycaster>();

        var font = GetFont();

        scoreText = CreateText("ScoreText", 0, 0, 20, 40, 28, font, TextAnchor.UpperLeft);
        comboText = CreateText("ComboText", 0, 1, 20, 80, 24, font, TextAnchor.UpperLeft);
        levelText = CreateText("LevelText", 0, 2, 20, 120, 22, font, TextAnchor.UpperLeft);
        fragmentText = CreateText("FragmentText", 0, 3, 20, 155, 22, font, TextAnchor.UpperLeft);
        integrityText = CreateText("IntegrityText", 0, 4, 20, 190, 22, font, TextAnchor.UpperLeft);

        stateText = CreateText("StateText", 0, 0, 200, 250, 42, font, TextAnchor.MiddleCenter);
        stateSubText = CreateText("StateSubText", 0, 1, 180, 320, 24, font, TextAnchor.MiddleCenter);

        var pulseGo = new GameObject("BeatPulse");
        pulseGo.transform.SetParent(canvasGo.transform, false);
        beatPulse = pulseGo.AddComponent<Image>();
        beatPulse.color = new Color(1f, 0.85f, 0.6f, 0.18f);
        var rt = pulseGo.AddComponent<RectTransform>();
        rt.anchorMin = new Vector2(0.5f, 0.5f);
        rt.anchorMax = new Vector2(0.5f, 0.5f);
        rt.pivot = new Vector2(0.5f, 0.5f);
        rt.anchoredPosition = Vector2.zero;
        rt.sizeDelta = new Vector2(60f, 60f);
    }

    Font GetFont()
    {
        Font f = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
        if (f == null) f = Font.CreateDynamicFontFromOSFont("Arial", 24);
        return f;
    }

    Text CreateText(string name, float parentX, float parentY, float w, float h, int size, Font font, TextAnchor align)
    {
        var go = new GameObject(name);
        go.transform.SetParent(canvas.transform, false);
        var rt = go.AddComponent<RectTransform>();
        rt.anchorMin = new Vector2(0, 1);
        rt.anchorMax = new Vector2(0, 1);
        rt.pivot = new Vector2(0, 1);
        rt.anchoredPosition = new Vector2(20f + parentX, -20f - parentY);
        rt.sizeDelta = new Vector2(w, h);

        var t = go.AddComponent<Text>();
        t.font = font;
        t.fontSize = size;
        t.alignment = align;
        t.color = new Color(0.98f, 0.95f, 0.9f);
        return t;
    }

    public void Refresh()
    {
        if (Game == null) return;

        if (scoreText != null) scoreText.text = $"Score {Game.score}\nHigh {Game.save.highScore}";
        if (comboText != null) comboText.text = Game.combo > 1 ? $"Chord x{Game.combo}" : "";
        if (levelText != null) levelText.text = $"Level {Game.levelIndex + 1} / {Game.levelCount}  {Game.GetDifficultyName()}";
        if (fragmentText != null) fragmentText.text = $"Fragments {Game.fragments}";
        if (integrityText != null) integrityText.text = $"Integrity {new string('♥', Mathf.Max(0, Game.integrity))}";

        if (stateText != null && stateSubText != null)
        {
            switch (Game.state)
            {
                case Game.State.Menu:
                    stateText.text = "Hollow Chord";
                    stateSubText.text = $"Difficulty: {Game.GetDifficultyName()}\nSpace / Click to start\nJump on the beat";
                    break;
                case Game.State.Playing:
                    stateText.text = "";
                    stateSubText.text = "";
                    break;
                case Game.State.Paused:
                    stateText.text = "Paused";
                    stateSubText.text = "Space resume\nR restart\nM mute\nEsc menu";
                    break;
                case Game.State.LevelComplete:
                    stateText.text = "Chord Restored";
                    stateSubText.text = $"Level {Game.levelIndex + 1} complete";
                    break;
                case Game.State.GameOver:
                    stateText.text = "Silence Returns";
                    stateSubText.text = $"Score {Game.score}";
                    break;
                case Game.State.Victory:
                    stateText.text = "The Garden Sings";
                    stateSubText.text = $"Final Score {Game.score}";
                    break;
            }
        }
    }

    public void PulseBeat()
    {
        pulseTime = 1f;
        if (beatPulse != null)
        {
            beatPulse.color = new Color(1f, 0.9f, 0.7f, 0.35f);
            beatPulse.transform.localScale = Vector3.one * 1.4f;
        }
    }

    void Update()
    {
        if (beatPulse != null)
        {
            pulseTime = Mathf.Max(0f, pulseTime - Time.deltaTime * 3f);
            beatPulse.transform.localScale = Vector3.one * Mathf.Lerp(1f, 1.5f, pulseTime);
            beatPulse.color = new Color(1f, 0.85f, 0.6f, Mathf.Lerp(0.08f, 0.35f, pulseTime));
        }
    }
}
