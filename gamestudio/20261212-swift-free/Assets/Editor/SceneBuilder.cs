using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;

public static class SceneBuilder
{
    [MenuItem("Hollow Chord / Build Scene")]
    public static void Build()
    {
        var scene = SceneManager.CreateScene("HollowChord");
        SceneManager.SetActiveScene(scene);

        var gameGo = new GameObject("Game");

        var playerGo = new GameObject("Player");
        playerGo.transform.SetParent(gameGo.transform, false);
        playerGo.transform.position = new Vector3(-8f, 1.2f, 0f);
        var rb = playerGo.AddComponent<Rigidbody>();
        rb.mass = 1f;
        rb.constraints = RigidbodyConstraints.FreezeRotation;
        rb.drag = 0f;
        rb.angularDrag = 0.5f;
        var col = playerGo.AddComponent<CapsuleCollider>();
        col.center = Vector3.zero;
        col.radius = 0.35f;
        col.height = 1.2f;
        var player = playerGo.AddComponent<Player>();

        var beatGo = new GameObject("BeatDirector");
        beatGo.transform.SetParent(gameGo.transform, false);
        var beat = beatGo.AddComponent<BeatDirector>();

        var levelGo = new GameObject("LevelBuilder");
        levelGo.transform.SetParent(gameGo.transform, false);
        var levelBuilder = levelGo.AddComponent<LevelBuilder>();

        var hudGo = new GameObject("HUD");
        hudGo.transform.SetParent(gameGo.transform, false);
        var hud = hudGo.AddComponent<HUD>();

        var game = gameGo.AddComponent<Game>();
        game.player = player;
        game.beatDirector = beat;
        game.levelBuilder = levelBuilder;
        game.hud = hud;

        var camGo = new GameObject("Main Camera");
        camGo.tag = "MainCamera";
        var cam = camGo.AddComponent<Camera>();
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color(0.055f, 0.045f, 0.09f);
        cam.orthographic = true;
        cam.orthographicSize = 6f;
        camGo.transform.position = new Vector3(-8f, 2f, -10f);
        camGo.transform.rotation = Quaternion.identity;
        var camRig = camGo.AddComponent<CameraRig>();
        camRig.target = playerGo.transform;

        var sunGo = new GameObject("Sun");
        var sun = sunGo.AddComponent<Light>();
        sun.type = LightType.Directional;
        sun.color = new Color(1f, 0.82f, 0.62f);
        sun.intensity = 1.15f;
        sunGo.transform.rotation = Quaternion.Euler(50f, -30f, 0f);

        var ambGo = new GameObject("Ambient");
        var amb = ambGo.AddComponent<Light>();
        amb.type = LightType.Ambient;
        amb.color = new Color(0.32f, 0.27f, 0.48f);
        amb.intensity = 0.85f;

        CreateWorldBackdrop(gameGo.transform);
        CreateProceduralWorldSeeds(gameGo.transform);

        game.SetupDifficulty();
        game.LoadLevel();
        game.RefreshMenuAfterBuild();

        SceneManager.MarkSceneDirty(scene);
        EditorUtility.SetDirty(game);
    }

    static void CreateWorldBackdrop(Transform parent)
    {
        var root = new GameObject("WorldBackdrop").transform;
        root.SetParent(parent, false);

        for (int i = 0; i < 26; i++)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            go.name = "BackdropChimeOrb";
            go.transform.SetParent(root, false);
            go.transform.position = new Vector3(Random.Range(-14f, 140f), Random.Range(3.5f, 11f), Random.Range(-9f, -4f));
            go.transform.localScale = Vector3.one * Random.Range(0.35f, 1.35f);
            go.GetComponent<Collider>().enabled = false;

            var mat = new Material(Shader.Find("Standard"));
            float hue = Random.Range(0f, 1f);
            mat.color = new Color(0.38f + hue * 0.25f, 0.32f + hue * 0.18f, 0.58f + hue * 0.25f);
            mat.EnableKeyword("_EMISSION");
            mat.SetColor("_EmissionColor", mat.color * 0.55f);
            go.GetComponent<Renderer>().sharedMaterial = mat;
        }

        for (int i = 0; i < 9; i++)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = "BackdropClockSlab";
            go.transform.SetParent(root, false);
            go.transform.position = new Vector3(Random.Range(-12f, 138f), Random.Range(5f, 10f), Random.Range(-11f, -7f));
            go.transform.localScale = new Vector3(Random.Range(1.2f, 3.2f), Random.Range(3f, 7f), 0.5f);
            go.transform.rotation = Quaternion.Euler(0f, 0f, Random.Range(-12f, 12f));
            go.GetComponent<Collider>().enabled = false;

            var mat = new Material(Shader.Find("Standard"));
            mat.color = new Color(0.18f, 0.14f, 0.28f);
            mat.EnableKeyword("_EMISSION");
            mat.SetColor("_EmissionColor", new Color(0.08f, 0.05f, 0.16f));
            go.GetComponent<Renderer>().sharedMaterial = mat;
        }
    }

    static void CreateProceduralWorldSeeds(Transform parent)
    {
        var root = new GameObject("ProceduralWorldSeeds").transform;
        root.SetParent(parent, false);

        var startPad = GameObject.CreatePrimitive(PrimitiveType.Cube);
        startPad.name = "StartPad";
        startPad.transform.SetParent(root, false);
        startPad.transform.position = new Vector3(-8f, -0.6f, 0f);
        startPad.transform.localScale = new Vector3(5f, 1.6f, 3.2f);
        var startMat = new Material(Shader.Find("Standard"));
        startMat.color = new Color(0.32f, 0.25f, 0.4f);
        startPad.GetComponent<Renderer>().sharedMaterial = startMat;

        var seedOrb = GameObject.CreatePrimitive(PrimitiveType.Sphere);
        seedOrb.name = "SeedChime";
        seedOrb.transform.SetParent(root, false);
        seedOrb.transform.position = new Vector3(-8f, 2.2f, -1f);
        seedOrb.transform.localScale = Vector3.one * 0.55f;
        seedOrb.GetComponent<Collider>().enabled = false;
        var seedMat = new Material(Shader.Find("Standard"));
        seedMat.color = new Color(0.82f, 0.92f, 1f);
        seedMat.EnableKeyword("_EMISSION");
        seedMat.SetColor("_EmissionColor", new Color(0.55f, 0.85f, 1f) * 1.2f);
        seedOrb.GetComponent<Renderer>().sharedMaterial = seedMat;

        var gateSeed = GameObject.CreatePrimitive(PrimitiveType.Cube);
        gateSeed.name = "GateSeed";
        gateSeed.transform.SetParent(root, false);
        gateSeed.transform.position = new Vector3(92f, 2.5f, 0f);
        gateSeed.transform.localScale = new Vector3(1.1f, 5f, 3.8f);
        var gateMat = new Material(Shader.Find("Standard"));
        gateMat.color = new Color(0.92f, 0.84f, 0.58f);
        gateMat.EnableKeyword("_EMISSION");
        gateMat.SetColor("_EmissionColor", new Color(1f, 0.88f, 0.45f) * 0.7f);
        gateSeed.GetComponent<Renderer>().sharedMaterial = gateMat;
    }
}
