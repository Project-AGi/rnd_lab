using System.Collections.Generic;
using UnityEngine;

public class LevelBuilder : MonoBehaviour
{
    public Game Game { get; set; }
    public Vector3 StartPosition { get; private set; }
    public GateTrigger GateTrigger { get; private set; }

    private Transform levelRoot;
    private List<GameObject> collectibles = new List<GameObject>();
    private List<Rigidbody> hazards = new List<Rigidbody>();
    private float levelLength;
    private float gateX;
    private int difficulty;

    public void BuildLevel(int levelIndex, int difficultyIndex, int highScore)
    {
        ClearLevel();
        difficulty = Mathf.Clamp(difficultyIndex, 0, 2);
        levelLength = 82f + levelIndex * 34f + difficulty * 12f;
        gateX = levelLength;
        StartPosition = new Vector3(-8f, 1.2f, 0f);

        CreateLevelRoot();
        BuildGround();
        BuildCheckpoints();
        BuildHazards();
        BuildFragments();
        BuildGate();
        BuildBackdrop();
    }

    void CreateLevelRoot()
    {
        levelRoot = new GameObject("Level").transform;
        levelRoot.SetParent(transform, false);
    }

    void ClearLevel()
    {
        if (levelRoot != null) Destroy(levelRoot.gameObject);
        collectibles.Clear();
        hazards.Clear();
        GateTrigger = null;
    }

    void BuildGround()
    {
        float x = -12f;
        float segment = 6f + Random.Range(0f, 3f);
        int segmentIndex = 0;

        while (x < gateX + 10f)
        {
            bool gap = segmentIndex > 1 && segmentIndex < 16 && Random.value < 0.26f + difficulty * 0.05f;
            if (!gap)
            {
                CreateGroundBox(x + segment / 2f, segment, 2.2f, false);
            }

            x += segment;
            segment = Mathf.Clamp(5f + Random.Range(0f, 5f) + levelIndex * 0.3f, 5f, 10f);
            segmentIndex++;
        }
    }

    void CreateGroundBox(float centerX, float width, float height, bool checkpoint)
    {
        var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
        go.name = checkpoint ? "CheckpointPlatform" : "Ground";
        go.transform.SetParent(levelRoot, false);
        go.transform.position = new Vector3(centerX, -height / 2f + 0.2f, 0f);
        go.transform.localScale = new Vector3(width, height, 3.2f);

        var mat = new Material(Shader.Find("Standard"));
        if (checkpoint)
        {
            mat.color = new Color(0.42f, 0.72f, 0.68f);
            mat.EnableKeyword("_EMISSION");
            mat.SetColor("_EmissionColor", new Color(0.16f, 0.55f, 0.48f) * 0.55f);
        }
        else
        {
            mat.color = new Color(0.34f, 0.27f, 0.43f);
            mat.EnableKeyword("_EMISSION");
            mat.SetColor("_EmissionColor", new Color(0.08f, 0.05f, 0.12f));
        }
        go.GetComponent<Renderer>().sharedMaterial = mat;

        if (checkpoint)
        {
            var triggerGo = new GameObject("CheckpointTrigger");
            triggerGo.transform.SetParent(go.transform, false);
            triggerGo.transform.localPosition = Vector3.zero;
            triggerGo.transform.localScale = Vector3.one;
            var col = triggerGo.AddComponent<BoxCollider>();
            col.isTrigger = true;
            col.size = new Vector3(width, height + 1.5f, 3.4f);
            col.center = new Vector3(0f, 0.5f, 0f);
            triggerGo.AddComponent<Checkpoint>().LevelBuilder = this;
        }
    }

    void BuildHazards()
    {
        int count = 6 + levelIndex * 3 + difficulty * 2;
        for (int i = 0; i < count; i++)
        {
            float x = 18f + Random.Range(0f, Mathf.Max(12f, gateX - 34f));
            float y = Random.value < 0.42f ? 1.8f : 3.6f;
            CreateHazard(x, y, i % 2 == 0 ? 1.8f : 0f);
        }
    }

    void CreateHazard(float x, float y, float moveRange)
    {
        var go = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
        go.name = "ClockShard";
        go.transform.SetParent(levelRoot, false);
        go.transform.position = new Vector3(x, y, 0f);
        go.transform.localScale = new Vector3(0.8f, 1.4f, 0.8f);
        go.transform.rotation = Quaternion.Euler(0f, 0f, 45f);

        var mat = new Material(Shader.Find("Standard"));
        mat.color = new Color(0.95f, 0.55f, 0.35f);
        mat.EnableKeyword("_EMISSION");
        mat.SetColor("_EmissionColor", new Color(1f, 0.35f, 0.2f) * 0.7f);
        go.GetComponent<Renderer>().sharedMaterial = mat;

        var rb = go.AddComponent<Rigidbody>();
        rb.isKinematic = true;
        rb.constraints = RigidbodyConstraints.FreezeRotation;
        var col = go.GetComponent<Collider>();
        col.isTrigger = true;

        var hazard = go.AddComponent<Hazard>();
        hazard.MoveRange = moveRange;
        hazard.BaseY = y;
        hazards.Add(rb);
    }

    void BuildFragments()
    {
        int count = 12 + levelIndex * 4;
        for (int i = 0; i < count; i++)
        {
            float x = 6f + Random.Range(0f, Mathf.Max(12f, gateX - 14f));
            float y = 1.2f + Random.Range(0f, 3.5f);
            CreateFragment(x, y);
        }

        for (int i = 0; i < 5; i++)
        {
            float x = gateX - 28f + i * 2.2f;
            CreateFragment(x, 2.2f + Mathf.Sin(i * 0.9f) * 0.5f);
        }
    }

    void CreateFragment(float x, float y)
    {
        var go = GameObject.CreatePrimitive(PrimitiveType.Sphere);
        go.name = "Fragment";
        go.transform.SetParent(levelRoot, false);
        go.transform.position = new Vector3(x, y, 0f);
        go.transform.localScale = Vector3.one * 0.35f;

        var mat = new Material(Shader.Find("Standard"));
        mat.color = new Color(0.85f, 0.95f, 1f);
        mat.EnableKeyword("_EMISSION");
        mat.SetColor("_EmissionColor", new Color(0.55f, 0.85f, 1f) * 1.4f);
        go.GetComponent<Renderer>().sharedMaterial = mat;

        var col = go.GetComponent<Collider>();
        col.isTrigger = true;
        go.AddComponent<FragmentCollectible>();
        collectibles.Add(go);
    }

    void BuildCheckpoints()
    {
        for (int i = 1; i <= 3; i++)
        {
            float x = gateX * i / 4f;
            CreateGroundBox(x, 2.4f, 2.2f, true);
        }
    }

    void BuildGate()
    {
        var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
        go.name = "Gate";
        go.transform.SetParent(levelRoot, false);
        go.transform.position = new Vector3(gateX + 4f, 2.5f, 0f);
        go.transform.localScale = new Vector3(1.2f, 5f, 4f);

        var mat = new Material(Shader.Find("Standard"));
        mat.color = new Color(0.9f, 0.85f, 0.6f);
        mat.EnableKeyword("_EMISSION");
        mat.SetColor("_EmissionColor", new Color(1f, 0.9f, 0.5f) * 0.8f);
        go.GetComponent<Renderer>().sharedMaterial = mat;

        var col = go.GetComponent<Collider>();
        col.isTrigger = true;
        GateTrigger = go.AddComponent<GateTrigger>();
    }

    void BuildBackdrop()
    {
        for (int i = 0; i < 18; i++)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            go.name = "GardenOrb";
            go.transform.SetParent(levelRoot, false);
            go.transform.position = new Vector3(Random.Range(-10f, gateX + 10f), Random.Range(4f, 9f), Random.Range(-8f, -3f));
            go.transform.localScale = Vector3.one * Random.Range(0.4f, 1.2f);
            var mat = new Material(Shader.Find("Standard"));
            mat.color = new Color(0.45f + Random.value * 0.2f, 0.35f + Random.value * 0.2f, 0.65f + Random.value * 0.2f);
            go.GetComponent<Renderer>().sharedMaterial = mat;
            go.GetComponent<Collider>().enabled = false;
        }
    }
}

public class Checkpoint : MonoBehaviour
{
    public LevelBuilder LevelBuilder { get; set; }

    void OnTriggerEnter(Collider other)
    {
        var player = other.GetComponentInParent<Player>();
        if (player != null && LevelBuilder != null && LevelBuilder.Game != null)
        {
            LevelBuilder.Game.RegisterCheckpoint(transform.position);
        }
    }
}

public class Hazard : MonoBehaviour
{
    public float MoveRange; public float BaseY;
    private float t;

    void Update()
    {
        if (MoveRange > 0f)
        {
            t += Time.deltaTime;
            transform.position = new Vector3(transform.position.x, BaseY + Mathf.Sin(t * 2f) * MoveRange * 0.5f, 0f);
        }
    }

    void OnTriggerEnter(Collider other)
    {
        var player = other.GetComponentInParent<Player>();
        if (player != null) player.HitHazard();
    }
}

public class FragmentCollectible : MonoBehaviour
{
    void Update()
    {
        transform.Rotate(0f, 90f * Time.deltaTime, 0f);
        transform.position += Vector3.up * Mathf.Sin(Time.time * 3f + transform.position.x) * 0.004f;
    }

    void OnTriggerEnter(Collider other)
    {
        var player = other.GetComponentInParent<Player>();
        if (player == null) return;
        var game = player.Game;
        if (game == null) return;
        game.AddFragment();
        if (game.beatDirector != null) game.beatDirector.PlayFragment();
        Destroy(gameObject);
    }
}

public class GateTrigger : MonoBehaviour
{
    private bool playerInside;

    public bool IsPlayerInside() => playerInside;

    void OnTriggerEnter(Collider other)
    {
        var player = other.GetComponentInParent<Player>();
        if (player != null)
        {
            playerInside = true;
            if (player.Game != null && player.Game.state == Game.State.Playing)
            {
                player.Game.CompleteLevel();
            }
        }
    }

    void OnTriggerExit(Collider other)
    {
        var player = other.GetComponentInParent<Player>();
        if (player != null) playerInside = false;
    }
}
