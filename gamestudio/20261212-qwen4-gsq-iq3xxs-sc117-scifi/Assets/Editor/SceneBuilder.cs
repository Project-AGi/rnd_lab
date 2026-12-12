using UnityEngine;
using UnityEditor;
using Slagfall;

namespace Slagfall.Editor {
  public static class SceneBuilder {
    [MenuItem("Slagfall/Build Vertical Slice Scene")]
    public static void Build() {
      // Clear existing scene
      var old = GameObject.Find("Slagfall");
      if (old != null) Object.DestroyImmediate(old);
      foreach (var c in GameObject.FindObjectsOfType<CameraController>())
        Object.DestroyImmediate(c.gameObject);
      Db.Init();
      var root = new GameObject("Slagfall");
      // Lighting + atmosphere
      BuildAtmosphere(root);
      // World geometry
      var world = BuildWorld(root);
      // Battle arena (hidden, used by battle scene)
      BuildBattleArena(world);
      // Player + camera
      BuildPlayer(world);
      // NPCs
      BuildNpcs(world);
      // Pickups
      BuildPickups(world);
      // Interactables (shop, inn, reactor console)
      BuildInteractables(world);
      // Game manager
      var gm = root.AddComponent<Game>();
      gm.World = world;
      gm.Init();
      Debug.Log("Slagfall scene built.");
    }

    static void BuildAtmosphere(GameObject root) {
      RenderSettings.fog = true;
      RenderSettings.fogMode = FogMode.Exponential;
      RenderSettings.fogDensity = 0.018f;
      RenderSettings.fogColor = new Color(0.08f, 0.09f, 0.12f);
      RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
      RenderSettings.ambientLight = new Color(0.12f, 0.13f, 0.16f);
      var light = new GameObject("Key Light");
      light.transform.SetParent(root.transform);
      light.transform.position = new Vector3(20f, 40f, 10f);
      light.transform.rotation = Quaternion.Euler(50f, -30f, 0f);
      var l = light.AddComponent<Light>();
      l.type = LightType.Directional;
      l.color = new Color(0.7f, 0.75f, 0.85f);
      l.intensity = 0.5f;
      l.shadows = LightShadows.Soft;
    }

    static GameObject BuildWorld(GameObject root) {
      var world = new GameObject("World");
      world.transform.SetParent(root.transform);
      // Ground
      var ground = GameObject.CreatePrimitive(PrimitiveType.Cube);
      ground.name = "Ground";
      ground.transform.SetParent(world.transform);
      ground.transform.position = new Vector3(0f, -0.5f, 0f);
      ground.transform.localScale = new Vector3(120f, 1f, 120f);
      ground.GetComponent<MeshRenderer>().sharedMaterial = Mat.Floor("ground", new Color(0.18f,0.17f,0.16f), new Color(0.1f,0.09f,0.09f));
      // District buildings
      BuildDistrict(world);
      BuildFactory(world);
      BuildSlums(world);
      return world;
    }

    static void BuildDistrict(GameObject world) {
      // Industrial district: tall metal buildings with neon signage
      Vector3[] positions = new Vector3[] {
        new Vector3(-30f, 0f, 20f), new Vector3(-20f, 0f, 25f),
        new Vector3(-35f, 0f, 30f), new Vector3(-25f, 0f, 35f),
        new Vector3(-40f, 0f, 22f)
      };
      Color[] neonColors = new Color[] {
        new Color(0.9f,0.3f,0.6f), new Color(0.3f,0.8f,0.9f),
        new Color(0.9f,0.7f,0.2f), new Color(0.5f,0.4f,0.9f),
        new Color(0.9f,0.4f,0.2f)
      };
      string[] signs = new string[] {"RUSTLINE","HALCYON","VHARN","KETTLE","SLAG"};
      for (int i = 0; i < positions.Length; i++) {
        var b = GameObject.CreatePrimitive(PrimitiveType.Cube);
        b.name = "District_" + i;
        b.transform.SetParent(world.transform);
        b.transform.position = positions[i] + new Vector3(0f, 8f, 0f);
        b.transform.localScale = new Vector3(8f, 16f, 8f);
        b.GetComponent<MeshRenderer>().sharedMaterial = Mat.Metal("bld"+i, new Color(0.25f,0.24f,0.26f), 0.4f);
        // Neon sign
        var sign = GameObject.CreatePrimitive(PrimitiveType.Cube);
        sign.name = "Sign_" + i;
        sign.transform.SetParent(b.transform);
        sign.transform.localPosition = new Vector3(0f, 0.3f, -0.55f);
        sign.transform.localScale = new Vector3(0.7f, 0.15f, 0.05f);
        sign.GetComponent<MeshRenderer>().sharedMaterial = Mat.Neon("sign"+i, neonColors[i], 2.5f);
        var sl = new GameObject("SignLight_"+i);
        sl.transform.SetParent(b.transform);
        sl.transform.localPosition = new Vector3(0f, 0.3f, -1f);
        var l = sl.AddComponent<Light>();
        l.type = LightType.Point;
        l.color = neonColors[i];
        l.intensity = 3f;
        l.range = 8f;
      }
      // Shop building marker
      var shop = GameObject.CreatePrimitive(PrimitiveType.Cube);
      shop.name = "Shop";
      shop.transform.SetParent(world.transform);
      shop.transform.position = new Vector3(-28f, 3f, 15f);
      shop.transform.localScale = new Vector3(6f, 6f, 6f);
      shop.GetComponent<MeshRenderer>().sharedMaterial = Mat.Metal("shop", new Color(0.3f,0.28f,0.2f), 0.3f);
      var shopSign = GameObject.CreatePrimitive(PrimitiveType.Cube);
      shopSign.name = "ShopSign";
      shopSign.transform.SetParent(shop.transform);
      shopSign.transform.localPosition = new Vector3(0f, 0.5f, -0.55f);
      shopSign.transform.localScale = new Vector3(0.8f, 0.12f, 0.05f);
      shopSign.GetComponent<MeshRenderer>().sharedMaterial = Mat.Neon("shopsign", new Color(0.2f,0.9f,0.5f), 3f);
    }

    static void BuildFactory(GameObject world) {
      // Reactor/factory: large machinery, pipes, emissive cores
      var factoryBase = GameObject.CreatePrimitive(PrimitiveType.Cube);
      factoryBase.name = "FactoryBase";
      factoryBase.transform.SetParent(world.transform);
      factoryBase.transform.position = new Vector3(30f, 4f, -20f);
      factoryBase.transform.localScale = new Vector3(20f, 8f, 20f);
      factoryBase.GetComponent<MeshRenderer>().sharedMaterial = Mat.Metal("factory", new Color(0.2f,0.19f,0.2f), 0.6f);
      // Reactor core (glowing)
      var core = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
      core.name = "ReactorCore";
      core.transform.SetParent(factoryBase.transform);
      core.transform.localPosition = new Vector3(0f, 0.6f, 0f);
      core.transform.localScale = new Vector3(3f, 4f, 3f);
      core.GetComponent<MeshRenderer>().sharedMaterial = Mat.Neon("core", new Color(0.9f,0.5f,0.1f), 4f);
      var cl = new GameObject("CoreLight");
      cl.transform.SetParent(core.transform);
      var lc = cl.AddComponent<Light>();
      lc.type = LightType.Point;
      lc.color = new Color(0.9f,0.5f,0.1f);
      lc.intensity = 5f;
      lc.range = 15f;
      // Smokestacks
      for (int i = 0; i < 3; i++) {
        var stack = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
        stack.name = "Stack"+i;
        stack.transform.SetParent(factoryBase.transform);
        stack.transform.localPosition = new Vector3(-6f + i*6f, 1.2f, -6f);
        stack.transform.localScale = new Vector3(1.5f, 6f, 1.5f);
        stack.GetComponent<MeshRenderer>().sharedMaterial = Mat.Metal("stack"+i, new Color(0.22f,0.21f,0.2f), 0.5f);
      }
      // Pipes
      for (int i = 0; i < 4; i++) {
        var pipe = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
        pipe.name = "Pipe"+i;
        pipe.transform.SetParent(factoryBase.transform);
        pipe.transform.localPosition = new Vector3(-8f + i*5f, 0.3f, 8f);
        pipe.transform.rotation = Quaternion.Euler(90f, 0f, 0f);
        pipe.transform.localScale = new Vector3(0.4f, 8f, 0.4f);
        pipe.GetComponent<MeshRenderer>().sharedMaterial = Mat.Metal("pipe"+i, new Color(0.3f,0.28f,0.25f), 0.7f);
      }
    }

    static void BuildSlums(GameObject world) {
      // Shanties: small varied boxes with warm light
      System.Random rnd = new System.Random(42);
      for (int i = 0; i < 12; i++) {
        float angle = (float)i / 12f * Mathf.PI * 2f;
        float radius = 25f + (float)rnd.NextDouble() * 10f;
        var s = GameObject.CreatePrimitive(PrimitiveType.Cube);
        s.name = "Shanty"+i;
        s.transform.SetParent(world.transform);
        s.transform.position = new Vector3(Mathf.Cos(angle)*radius - 10f, 2f, Mathf.Sin(angle)*radius - 30f);
        s.transform.localScale = new Vector3(3f + (float)rnd.NextDouble()*2f, 4f, 3f + (float)rnd.NextDouble()*2f);
        s.transform.rotation = Quaternion.Euler(0f, (float)rnd.NextDouble()*360f, 0f);
        Color c = new Color(0.2f + (float)rnd.NextDouble()*0.1f, 0.18f, 0.15f);
        s.GetComponent<MeshRenderer>().sharedMaterial = Mat.Grime("slum"+i, c, new Color(0.12f,0.1f,0.08f), 4);
        // Warm window light
        var w = new GameObject("Window"+i);
        w.transform.SetParent(s.transform);
        w.transform.localPosition = new Vector3(0f, 0.2f, -0.55f);
        var lw = w.AddComponent<Light>();
        lw.type = LightType.Point;
        lw.color = new Color(0.9f,0.6f,0.3f);
        lw.intensity = 1.5f;
        lw.range = 4f;
      }
    }

    static void BuildBattleArena(GameObject world) {
      var arena = new GameObject("BattleArena");
      arena.transform.SetParent(world.transform);
      arena.transform.position = new Vector3(0f, 0f, 200f); // far away, used in battle
      var floor = GameObject.CreatePrimitive(PrimitiveType.Cube);
      floor.name = "ArenaFloor";
      floor.transform.SetParent(arena.transform);
      floor.transform.localScale = new Vector3(30f, 1f, 20f);
      floor.GetComponent<MeshRenderer>().sharedMaterial = Mat.Metal("arenafloor", new Color(0.15f,0.14f,0.18f), 0.5f);
      var back = GameObject.CreatePrimitive(PrimitiveType.Cube);
      back.name = "ArenaBack";
      back.transform.SetParent(arena.transform);
      back.transform.position = new Vector3(0f, 5f, 10f);
      back.transform.localScale = new Vector3(30f, 10f, 1f);
      back.GetComponent<MeshRenderer>().sharedMaterial = Mat.Neon("arenaback", new Color(0.2f,0.3f,0.5f), 1f);
      arena.SetActive(false);
    }

    static void BuildPlayer(GameObject world) {
      var player = new GameObject("Player");
      player.transform.SetParent(world.transform);
      player.transform.position = new Vector3(-18f, 1f, 8f);
      var body = GameObject.CreatePrimitive(PrimitiveType.Capsule);
      body.name = "Body";
      body.transform.SetParent(player.transform);
      body.transform.localScale = new Vector3(0.8f, 1.2f, 0.8f);
      body.GetComponent<MeshRenderer>().sharedMaterial = Mat.Paint("player", new Color(0.6f,0.4f,0.2f));
      var pc = player.AddComponent<PlayerController>();
      pc.Init();
    }

    static void BuildNpcs(GameObject world) {
      // NPC: Overseer Dask (quest giver) in district
      var dask = new GameObject("NPC_Dask");
      dask.transform.SetParent(world.transform);
      dask.transform.position = new Vector3(-28f, 1f, 18f);
      var db = GameObject.CreatePrimitive(PrimitiveType.Capsule);
      db.name = "Body";
      db.transform.SetParent(dask.transform);
      db.transform.localScale = new Vector3(0.8f, 1.2f, 0.8f);
      db.GetComponent<MeshRenderer>().sharedMaterial = Mat.Paint("dask", new Color(0.3f,0.5f,0.7f));
      var nd = dask.AddComponent<NpcDialogue>();
      nd.speakerName = "Overseer Dask";
      nd.npcId = "dask";
      // NPC: Slum scavenger
      var scav = new GameObject("NPC_Scavenger");
      scav.transform.SetParent(world.transform);
      scav.transform.position = new Vector3(-10f, 1f, -30f);
      var sb = GameObject.CreatePrimitive(PrimitiveType.Capsule);
      sb.name = "Body";
      sb.transform.SetParent(scav.transform);
      sb.transform.localScale = new Vector3(0.8f, 1.2f, 0.8f);
      sb.GetComponent<MeshRenderer>().sharedMaterial = Mat.Paint("scav", new Color(0.5f,0.3f,0.2f));
      var ns = scav.AddComponent<NpcDialogue>();
      ns.speakerName = "Scavenger Mott";
      ns.npcId = "scavenger";
    }

    static void BuildPickups(GameObject world) {
      // Ignition cores in slums
      for (int i = 0; i < 3; i++) {
        var p = GameObject.CreatePrimitive(PrimitiveType.Sphere);
        p.name = "Pickup_Core" + i;
        p.transform.SetParent(world.transform);
        p.transform.position = new Vector3(-15f + i*8f, 1f, -35f + i*5f);
        p.transform.localScale = Vector3.one * 0.6f;
        p.GetComponent<MeshRenderer>().sharedMaterial = Mat.Neon("pickup"+i, new Color(0.9f,0.7f,0.2f), 3f);
        var pk = p.AddComponent<Pickup>();
        pk.itemId = "q_core";
        pk.count = 1;
      }
    }

    static void BuildInteractables(GameObject world) {
      // Inn / rest pod
      var inn = GameObject.CreatePrimitive(PrimitiveType.Cube);
      inn.name = "Inn";
      inn.transform.SetParent(world.transform);
      inn.transform.position = new Vector3(-22f, 2f, 15f);
      inn.transform.localScale = new Vector3(4f, 4f, 4f);
      inn.GetComponent<MeshRenderer>().sharedMaterial = Mat.Neon("inn", new Color(0.3f,0.6f,0.9f), 2f);
      var ir = inn.AddComponent<InnRest>();
      // Reactor console (quest objective)
      var console = GameObject.CreatePrimitive(PrimitiveType.Cube);
      console.name = "ReactorConsole";
      console.transform.SetParent(world.transform);
      console.transform.position = new Vector3(30f, 2f, -20f);
      console.transform.localScale = new Vector3(2f, 2f, 2f);
      console.GetComponent<MeshRenderer>().sharedMaterial = Mat.Neon("console", new Color(0.9f,0.3f,0.2f), 2f);
      var rc = console.AddComponent<ReactorConsole>();
    }
  }
}
