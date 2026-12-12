using UnityEngine;
using UnityEditor;
using System.Collections.Generic;

/// <summary>Procedural scene builder: constructs the whole arena from primitives.</summary>
public static class SceneBuilder
{
    public static void Build()
    {
        // Wipe existing scene objects (keep nothing)
        var root = new GameObject("NeonDrift_Scene");
        // Clear default scene
        var existing = Object.FindObjectsOfType<GameObject>();
        foreach (var go in existing)
        {
            if (go.name == "NeonDrift_Scene") continue;
            if (go.scene.name == "Default" || go.scene.name == "")
                Object.DestroyImmediate(go);
        }

        // Camera
        var camGO = new GameObject("Main Camera");
        camGO.transform.position = new Vector3(0f, 12f, 0f);
        camGO.transform.rotation = Quaternion.Euler(90f, 0f, 0f);
        var cam = camGO.AddComponent<Camera>();
        cam.orthographic = true;
        cam.orthographicSize = 7f;
        cam.backgroundColor = new Color(0.02f, 0.02f, 0.05f);
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.nearClipPlane = 0.1f;
        cam.farClipPlane = 100f;
        cam.tag = "MainCamera";

        // Lights
        var lightGO = new GameObject("Key Light");
        lightGO.transform.position = new Vector3(4f, 10f, 2f);
        var light = lightGO.AddComponent<Light>();
        light.type = LightType.Directional;
        light.intensity = 1.1f;
        light.color = new Color(0.9f, 0.95f, 1f);
        light.transform.rotation = Quaternion.Euler(50f, -30f, 0f);

        var amb = new GameObject("Ambient");
        amb.transform.position = new Vector3(0f, 5f, 0f);
        var ambLight = amb.AddComponent<Light>();
        ambLight.type = LightType.Point;
        ambLight.intensity = 0.6f;
        ambLight.color = new Color(0.3f, 0.5f, 1f);
        ambLight.range = 30f;

        // Floor
        var floorGO = new GameObject("Arena Floor");
        var floor = floorGO.AddComponent<MeshRenderer>();
        floorGO.AddComponent<BoxCollider>();
        var floorFilter = floorGO.AddComponent<MeshFilter>();
        floorFilter.sharedMesh = CreatePlane(24f, 24f);
        var floorMat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
        if (floorMat == null) floorMat = new Material(Shader.Find("Standard"));
        floorMat.SetTexture("_BaseMap", TextureFactory.ArenaFloor(256));
        floorMat.SetTexture("_MainTex", TextureFactory.ArenaFloor(256));
        floorMat.SetFloat("_Smoothness", 0.2f);
        floorMat.SetFloat("_Glossiness", 0.2f);
        floor.sharedMaterial = floorMat;
        floorGO.transform.position = new Vector3(0f, -0.05f, 0f);
        floorGO.transform.rotation = Quaternion.Euler(90f, 0f, 0f);

        // Neon walls
        BuildWalls();

        // Game root
        var gameGO = new GameObject("GameManager");
        gameGO.AddComponent<GameManager>();

        var audioGO = new GameObject("AudioManager");
        audioGO.AddComponent<AudioManager>();

        // Save scene
        var scene = UnityEditor.SceneManagement.EditorSceneManager.GetActiveScene();
        UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene, "Assets/Scenes/NeonDrift.unity");
    }

    static Mesh CreatePlane(float w, float h)
    {
        var mesh = new Mesh();
        mesh.name = "Plane";
        mesh.vertices = new Vector3[]
        {
            new Vector3(-w/2f, 0f, -h/2f),
            new Vector3( w/2f, 0f, -h/2f),
            new Vector3( w/2f, 0f,  h/2f),
            new Vector3(-w/2f, 0f,  h/2f)
        };
        mesh.uv = new Vector2[] { new Vector2(0,0), new Vector2(1,0), new Vector2(1,1), new Vector2(0,1) };
        mesh.triangles = new int[] { 0, 2, 1, 0, 3, 2 };
        mesh.RecalculateNormals();
        mesh.RecalculateBounds();
        return mesh;
    }

    static void BuildWalls()
    {
        float half = 12f;
        float thick = 0.5f;
        float height = 0.6f;
        var mat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
        if (mat == null) mat = new Material(Shader.Find("Standard"));
        mat.SetColor("_BaseColor", new Color(0.1f, 0.9f, 1f));
        mat.SetColor("_EmissionColor", new Color(0.1f, 0.9f, 1f) * 2f);
        mat.SetFloat("_Smoothness", 0.8f);

        var walls = new GameObject("Arena Walls");
        AddWall(walls.transform, new Vector3(0f, 0.3f,  half), new Vector3(half*2f, height, thick), mat);
        AddWall(walls.transform, new Vector3(0f, 0.3f, -half), new Vector3(half*2f, height, thick), mat);
        AddWall(walls.transform, new Vector3( half, 0.3f, 0f), new Vector3(thick, height, half*2f), mat);
        AddWall(walls.transform, new Vector3(-half, 0.3f, 0f), new Vector3(thick, height, half*2f), mat);
    }

    static void AddWall(Transform parent, Vector3 pos, Vector3 size, Material mat)
    {
        var go = new GameObject("Wall");
        go.transform.SetParent(parent);
        go.transform.position = pos;
        var filter = go.AddComponent<MeshFilter>();
        filter.sharedMesh = CreateBox(size.x, size.y, size.z);
        var rend = go.AddComponent<MeshRenderer>();
        rend.sharedMaterial = mat;
        go.AddComponent<BoxCollider>();
    }

    static Mesh CreateBox(float w, float h, float d)
    {
        var mesh = new Mesh();
        mesh.name = "Box";
        float hw = w/2f, hh = h/2f, hd = d/2f;
        mesh.vertices = new Vector3[]
        {
            new Vector3(-hw,-hh,-hd), new Vector3( hw,-hh,-hd), new Vector3( hw, hh,-hd), new Vector3(-hw, hh,-hd),
            new Vector3(-hw,-hh, hd), new Vector3( hw,-hh, hd), new Vector3( hw, hh, hd), new Vector3(-hw, hh, hd)
        };
        mesh.triangles = new int[]
        {
            0,2,1, 0,3,2, // back
            4,5,6, 4,6,7, // front
            0,1,5, 0,5,4, // bottom
            2,3,7, 2,7,6, // top
            0,4,7, 0,7,3, // left
            1,2,6, 1,6,5  // right
        };
        mesh.RecalculateNormals();
        mesh.RecalculateBounds();
        return mesh;
    }
}
