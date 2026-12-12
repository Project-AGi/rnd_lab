using UnityEngine;

/// <summary>Player pilot: WASD/arrow movement, mouse aim, auto-fire, upgrades.</summary>
public class Player : MonoBehaviour
{
    public static Player Instance;

    public float maxHp = 100f;
    public float hp = 100f;
    public float speed = 5.5f;
    public float damage = 12f;
    public float fireRate = 4f;      // shots per second
    public int bullets = 1;
    public int pierce = 0;
    public float magnetRadius = 2.5f;
    public float fireTimer = 0f;
    public float hurtTimer = 0f;

    SpriteRenderer _renderer;
    GameManager _gm;

    public static Player Spawn(GameManager gm)
    {
        var go = new GameObject("Player");
        var p = go.AddComponent<Player>();
        p._gm = gm;
        p._renderer = go.AddComponent<SpriteRenderer>();
        p._renderer.sprite = SpriteFactory.PlayerSprite();
        p._renderer.sortingOrder = 10;
        p.transform.position = Vector3.zero;
        Instance = p;
        return p;
    }

    void Update()
    {
        if (_gm == null || _gm.state != GameManager.State.Playing) return;

        // Movement (WASD / arrows)
        float mx = Input.GetAxisRaw("Horizontal");
        float my = Input.GetAxisRaw("Vertical");
        Vector2 move = new Vector2(mx, my);
        if (move.magnitude > 1f) move.Normalize();
        transform.position += new Vector3(move.x, 0f, move.y) * speed * Time.deltaTime;

        // Clamp to arena
        float half = 11.2f;
        Vector3 pos = transform.position;
        pos.x = Mathf.Clamp(pos.x, -half, half);
        pos.z = Mathf.Clamp(pos.z, -half, half);
        transform.position = pos;

        // Aim at mouse
        Vector3 mouseWorld = Camera.main.ScreenToWorldPoint(Input.mousePosition);
        mouseWorld.z = 0f;
        Vector2 aim = new Vector2(mouseWorld.x - pos.x, mouseWorld.z - pos.z);
        if (aim.magnitude > 0.05f)
        {
            float ang = Mathf.Atan2(aim.y, aim.x) * Mathf.Rad2Deg;
            transform.rotation = Quaternion.Euler(0f, 0f, -ang);
        }

        // Auto-fire
        fireTimer -= Time.deltaTime;
        if (fireTimer <= 0f)
        {
            fireTimer = 1f / fireRate;
            Fire(aim);
        }

        if (hurtTimer > 0f)
        {
            hurtTimer -= Time.deltaTime;
            if (hurtTimer <= 0f) _renderer.color = Color.white;
        }
    }

    void Fire(Vector2 aim)
    {
        Vector2 dir = aim.magnitude > 0.05f ? aim.normalized : Vector2.right;
        float spread = 0.12f;
        for (int i = 0; i < bullets; i++)
        {
            float offset = (i - (bullets - 1) * 0.5f) * spread;
            float ang = Mathf.Atan2(dir.y, dir.x) + offset;
            Vector2 d = new Vector2(Mathf.Cos(ang), Mathf.Sin(ang));
            Projectile.Spawn(transform.position, d, 14f, damage, pierce, true);
        }
        AudioManager.Instance?.Shoot();
    }

    public void ApplyUpgrade(int index)
    {
        switch (index)
        {
            case 0: damage *= 1.4f; break;                       // Damage Boost
            case 1: fireRate *= 1.3f; break;                     // Rapid Fire
            case 2: speed *= 1.2f; break;                        // Swift Servos
            case 3: maxHp += 30f; hp = Mathf.Min(maxHp, hp + 30f); break; // Reinforced Plating
            case 4: bullets += 1; break;                         // Twin Shot
            case 5: magnetRadius *= 1.6f; break;                 // Magnet Core
            case 6: pierce += 1; break;                           // Piercing Rounds
            case 7: damage *= 1.25f; fireRate *= 1.15f; break;    // Overcharge
        }
    }

    public void TakeDamage(float amount)
    {
        if (_gm == null || _gm.state != GameManager.State.Playing) return;
        hp -= amount;
        hurtTimer = 0.18f;
        _renderer.color = new Color(1f, 0.45f, 0.45f);
        AudioManager.Instance?.Hurt();
        ScreenShake.Instance?.Shake(0.35f);
        if (hp <= 0f)
        {
            hp = 0f;
            _gm.GameOver();
        }
    }

    public void Heal(float amount)
    {
        hp = Mathf.Min(maxHp, hp + amount);
    }
}
