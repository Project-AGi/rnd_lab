using UnityEngine;

public class Player : MonoBehaviour
{
    public Game Game { get; set; }
    public bool Grounded { get; private set; }
    public bool Invulnerable { get; private set; }

    private Rigidbody rb;
    private float invulnTimer;
    private float jumpVelocity = 7.6f;
    private float gravity = -18f;
    private float runSpeed = 6.2f;
    private bool wasGrounded;

    void Awake()
    {
        if (rb == null) rb = GetComponent<Rigidbody>();
        if (rb == null) rb = GetComponentInChildren<Rigidbody>();
        if (rb == null) rb = gameObject.AddComponent<Rigidbody>();
        rb.constraints = RigidbodyConstraints.FreezeRotation;
        rb.drag = 0f;
        rb.angularDrag = 0.5f;

        var col = GetComponent<CapsuleCollider>();
        if (col == null) col = GetComponentInChildren<CapsuleCollider>();
        if (col == null) col = gameObject.AddComponent<CapsuleCollider>();
        col.center = new Vector3(0f, 0f, 0f);
        col.radius = 0.35f;
        col.height = 1.2f;

        CreateCoreVisual();
    }

    void CreateCoreVisual()
    {
        if (FindChildByTag("Core") != null) return;
        var core = GameObject.CreatePrimitive(PrimitiveType.Sphere);
        core.name = "Core";
        core.tag = "Core";
        core.transform.SetParent(transform, false);
        core.transform.localPosition = Vector3.zero;
        core.transform.localScale = new Vector3(0.55f, 0.7f, 0.55f);
        core.GetComponent<Collider>().enabled = false;
        var mat = new Material(Shader.Find("Standard"));
        mat.color = new Color(1f, 0.88f, 0.72f);
        mat.EnableKeyword("_EMISSION");
        mat.SetColor("_EmissionColor", new Color(1f, 0.55f, 0.25f) * 1.2f);
        core.GetComponent<Renderer>().sharedMaterial = mat;
    }

    Transform FindChildByTag(string tag)
    {
        foreach (Transform t in transform)
        {
            if (t.CompareTag(tag)) return t;
        }
        return null;
    }

    void Start()
    {
        Reset();
    }

    public void Reset()
    {
        if (rb != null) rb.velocity = Vector3.zero;
        invulnTimer = 0f;
        Invulnerable = false;
        Grounded = true;
        wasGrounded = true;
    }

    void FixedUpdate()
    {
        if (Game == null || Game.state != Game.State.Playing) return;

        float speed = runSpeed * Game.speedMultiplier;
        Vector3 vel = rb.velocity;
        vel.x = speed;
        vel.z = 0f;

        if (!Grounded)
        {
            vel.y += gravity * Time.fixedDeltaTime;
        }
        else
        {
            vel.y = Mathf.Min(vel.y, 0.1f);
        }

        rb.velocity = vel;

        if (invulnTimer > 0f)
        {
            invulnTimer -= Time.fixedDeltaTime;
            if (invulnTimer <= 0f) Invulnerable = false;
        }
    }

    void Update()
    {
        if (Game == null) return;

        if (Game.state == Game.State.Playing)
        {
            CheckGrounded();
            Animate();
        }
    }

    void CheckGrounded()
    {
        Vector3 origin = transform.position + new Vector3(0f, -0.35f, 0f);
        bool grounded = Physics.Raycast(origin, Vector3.down, 0.25f);
        Grounded = grounded;

        wasGrounded = grounded;
    }

    public void Jump()
    {
        if (!Grounded) return;
        if (Game == null) return;

        var vel = rb.velocity;
        vel.y = jumpVelocity;
        rb.velocity = vel;
        Grounded = false;

        if (Game.beatDirector != null)
        {
            bool onBeat = Game.beatDirector.IsOnBeat(Game.beatTolerance);
            if (onBeat)
            {
                Game.AddBeatBonus();
                Game.beatDirector.PlayJump(true);
                SpawnBeatRing(true);
            }
            else
            {
                Game.BreakCombo();
                Game.beatDirector.PlayJump(false);
                SpawnBeatRing(false);
            }
        }
    }

    public void GiveInvulnerability(float seconds)
    {
        invulnTimer = seconds;
        Invulnerable = true;
    }

    public void HitHazard()
    {
        if (Invulnerable || Game == null) return;
        Game.LoseIntegrity("hazard");
        GiveInvulnerability(1.4f);
    }

    void SpawnBeatRing(bool good)
    {
        var ring = GameObject.CreatePrimitive(PrimitiveType.Torus);
        ring.name = "BeatRing";
        ring.transform.SetParent(transform, false);
        ring.transform.position = transform.position + new Vector3(0f, -0.2f, 0f);
        ring.transform.rotation = Quaternion.Euler(90f, 0f, 0f);
        ring.transform.localScale = new Vector3(0.4f, 0.4f, 0.4f);
        ring.GetComponent<Collider>().enabled = false;
        var mat = new Material(Shader.Find("Standard"));
        mat.color = good ? new Color(0.75f, 1f, 0.85f) : new Color(1f, 0.75f, 0.65f);
        mat.EnableKeyword("_EMISSION");
        mat.SetColor("_EmissionColor", mat.color * 1.5f);
        ring.GetComponent<Renderer>().sharedMaterial = mat;
        Destroy(ring, 0.6f);
    }

    void Animate()
    {
        transform.localRotation = Quaternion.Euler(0f, 0f, 0f);
        transform.localScale = Vector3.one * (Invulnerable ? 0.92f + Mathf.Sin(Time.time * 25f) * 0.03f : 1f);
    }
}
