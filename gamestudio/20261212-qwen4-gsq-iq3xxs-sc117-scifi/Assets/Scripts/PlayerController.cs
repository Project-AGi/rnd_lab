using UnityEngine;

namespace Slagfall {
  public class PlayerController : MonoBehaviour {
    public float MoveSpeed = 6f;
    public float RunSpeed = 10f;
    public float RotateSpeed = 8f;
    public Transform Target;
    private Vector3 _move;
    private Rigidbody _rb;
    private CharacterController _cc;

    void Awake() { Init(); }
    public void Init() {
      _cc = GetComponent<CharacterController>();
      if (_cc == null) _cc = gameObject.AddComponent<CharacterController>();
      _cc.height = 2f;
      _cc.radius = 0.5f;
      _cc.center = new Vector3(0f, 1f, 0f);
      _rb = GetComponent<Rigidbody>();
      if (_rb == null) _rb = gameObject.AddComponent<Rigidbody>();
      _rb.freezeRotation = true;
      _rb.useGravity = false;
    }

    void Update() {
      if (Game.Instance == null || Game.Instance.State != Game.GameState.Exploration) return;
      float h = Input.GetAxisRaw("Horizontal");
      float v = Input.GetAxisRaw("Vertical");
      float run = Input.GetKey(KeyCode.LeftShift) ? RunSpeed : MoveSpeed;
      Vector3 dir = new Vector3(h, 0f, v).normalized;
      if (Cam != null) {
        Vector3 camFwd = Vector3.ProjectOnPlane(Cam.transform.forward, Vector3.up).normalized;
        Vector3 camRight = Vector3.ProjectOnPlane(Cam.transform.right, Vector3.up).normalized;
        dir = camRight * dir.x + camFwd * dir.z;
      }
      _move = dir * run;
      if (dir.sqrMagnitude > 0.01f) {
        Quaternion target = Quaternion.LookRotation(dir);
        transform.rotation = Quaternion.Slerp(transform.rotation, target, RotateSpeed * Time.deltaTime);
      }
      _cc.Move(_move * Time.deltaTime);
      // Interaction
      if (Input.GetKeyDown(KeyCode.E) || Input.GetKeyDown(KeyCode.Space)) {
        Interact();
      }
    }

    void Interact() {
      if (Game.Instance == null) return;
      Collider[] hits = Physics.OverlapSphere(transform.position, 3f);
      foreach (var h in hits) {
        var npc = h.GetComponent<NpcDialogue>();
        if (npc != null) { npc.Talk(); return; }
        var inn = h.GetComponent<InnRest>();
        if (inn != null) { inn.Use(); return; }
        var rc = h.GetComponent<ReactorConsole>();
        if (rc != null) { rc.Use(); return; }
        var shop = h.GetComponent<Shop>();
        if (shop != null) { shop.Open(); return; }
      }
    }

    public CameraController Cam { get; set; }
  }
}
