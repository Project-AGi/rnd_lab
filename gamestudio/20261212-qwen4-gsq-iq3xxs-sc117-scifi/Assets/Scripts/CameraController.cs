using UnityEngine;

namespace Slagfall {
  public class CameraController : MonoBehaviour {
    public Transform Target;
    public float Distance = 12f;
    public float Height = 8f;
    public float Smooth = 5f;
    public float OrbitSpeed = 100f;
    public float ZoomMin = 6f;
    public float ZoomMax = 20f;
    private float _orbitAngle;
    private float _zoom = 12f;

    public void Snap() { if (Target != null) { transform.position = Target.position + new Vector3(0f, Height, -Distance); transform.LookAt(Target.position + Vector3.up * 1.5f); } }
    void Update() {
      if (Target == null) return;
      if (Game.Instance != null && Game.Instance.State != Game.GameState.Exploration) return;
      // Orbit with mouse or keys
      if (Input.GetKey(KeyCode.Comma)) _orbitAngle -= OrbitSpeed * Time.deltaTime;
      if (Input.GetKey(KeyCode.Period)) _orbitAngle += OrbitSpeed * Time.deltaTime;
      _zoom = Mathf.Clamp(_zoom + Input.mouseScrollDelta.y * -2f, ZoomMin, ZoomMax);
      float targetX = Target.position.x + Mathf.Sin(_orbitAngle) * _zoom;
      float targetZ = Target.position.z + Mathf.Cos(_orbitAngle) * _zoom;
      float targetY = Target.position.y + Height;
      Vector3 desired = new Vector3(targetX, targetY, targetZ);
      transform.position = Vector3.Lerp(transform.position, desired, Smooth * Time.deltaTime);
      transform.LookAt(Target.position + Vector3.up * 1.5f);
    }
  }
}
