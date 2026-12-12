using UnityEngine;

/// <summary>Procedural texture generation: neon shapes drawn on canvas, no external assets.</summary>
public static class TextureFactory
{
    public static Texture2D Circle(Color c, int size = 64, float glow = 0.9f)
    {
        var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
        tex.filterMode = FilterMode.Bilinear;
        tex.wrapMode = TextureWrapMode.Clamp;
        float r = size * 0.5f;
        for (int y = 0; y < size; y++)
        for (int x = 0; x < size; x++)
        {
            float dx = x - r + 0.5f, dy = y - r + 0.5f;
            float d = Mathf.Sqrt(dx * dx + dy * dy) / r;
            float a = Mathf.Clamp01(1f - d);
            a = Mathf.Pow(a, 1.6f) * glow;
            Color col = Color.Lerp(c * 0.25f, c, a);
            col.a = a;
            tex.SetPixel(x, y, col);
        }
        tex.Apply();
        return tex;
    }

    public static Texture2D Ring(Color c, int size = 64)
    {
        var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
        tex.filterMode = FilterMode.Bilinear;
        float r = size * 0.5f;
        for (int y = 0; y < size; y++)
        for (int x = 0; x < size; x++)
        {
            float dx = x - r + 0.5f, dy = y - r + 0.5f;
            float d = Mathf.Sqrt(dx * dx + dy * dy) / r;
            float a = Mathf.Clamp01(1f - Mathf.Abs(d - 0.7f) * 6f);
            tex.SetPixel(x, y, new Color(c.r, c.g, c.b, a));
        }
        tex.Apply();
        return tex;
    }

    public static Texture2D Chevron(Color c, int size = 64)
    {
        var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
        tex.filterMode = FilterMode.Bilinear;
        float r = size * 0.5f;
        for (int y = 0; y < size; y++)
        for (int x = 0; x < size; x++)
        {
            float dx = x - r + 0.5f, dy = y - r + 0.5f;
            // triangle pointing up (+y)
            float tri = Mathf.Clamp01(1f - Mathf.Abs(dx) / (r * 0.8f * (1f - dy / r)));
            bool inTri = dy > -r * 0.7f && dy < r * 0.7f && Mathf.Abs(dx) < (r * 0.8f) * (1f - dy / r);
            float a = inTri ? 1f : 0f;
            if (inTri)
            {
                float edge = Mathf.Clamp01((r * 0.8f * (1f - dy / r) - Mathf.Abs(dx)) / 4f);
                a = Mathf.Min(1f, edge + 0.4f);
                Color col = Color.Lerp(c * 0.4f, c, 0.6f);
                col.a = a;
                tex.SetPixel(x, y, col);
            }
            else tex.SetPixel(x, y, new Color(0,0,0,0));
        }
        tex.Apply();
        return tex;
    }

    public static Texture2D Square(Color c, int size = 64, float corner = 0.25f)
    {
        var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
        tex.filterMode = FilterMode.Bilinear;
        float r = size * 0.5f;
        float half = r * (1f - corner);
        for (int y = 0; y < size; y++)
        for (int x = 0; x < size; x++)
        {
            float dx = Mathf.Abs(x - r + 0.5f), dy = Mathf.Abs(y - r + 0.5f);
            float a = (dx < half && dy < half) ? 1f : 0f;
            float edge = Mathf.Clamp01((half - Mathf.Max(dx, dy)) / 3f);
            a = Mathf.Max(a, edge);
            tex.SetPixel(x, y, new Color(c.r, c.g, c.b, a));
        }
        tex.Apply();
        return tex;
    }

    public static Texture2D Hexagon(Color c, int size = 64)
    {
        var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
        tex.filterMode = FilterMode.Bilinear;
        float r = size * 0.5f;
        for (int y = 0; y < size; y++)
        for (int x = 0; x < size; x++)
        {
            float dx = x - r + 0.5f, dy = y - r + 0.5f;
            float ang = Mathf.Atan2(dy, dx);
            float d = Mathf.Sqrt(dx * dx + dy * dy);
            float hex = r * 0.85f / Mathf.Cos(Mathf.DeltaAngle(ang * Mathf.Rad2Deg, 30f) * Mathf.Deg2Rad);
            float a = d < hex ? 1f : 0f;
            float edge = Mathf.Clamp01((hex - d) / 3f);
            a = Mathf.Max(a, edge);
            tex.SetPixel(x, y, new Color(c.r, c.g, c.b, a));
        }
        tex.Apply();
        return tex;
    }

    public static Texture2D Diamond(Color c, int size = 64)
    {
        var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
        tex.filterMode = FilterMode.Bilinear;
        float r = size * 0.5f;
        for (int y = 0; y < size; y++)
        for (int x = 0; y < size; x++)
        {
            float dx = Mathf.Abs(x - r + 0.5f), dy = Mathf.Abs(y - r + 0.5f);
            float a = (dx + dy < r * 0.85f) ? 1f : 0f;
            float edge = Mathf.Clamp01((r * 0.85f - (dx + dy)) / 3f);
            a = Mathf.Max(a, edge);
            tex.SetPixel(x, y, new Color(c.r, c.g, c.b, a));
        }
        tex.Apply();
        return tex;
    }

    public static Texture2D ArenaFloor(int size = 256, Color baseCol = new Color(0.03f, 0.04f, 0.08f), Color lineCol = new Color(0.12f, 0.35f, 0.55f))
    {
        var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
        tex.filterMode = FilterMode.Bilinear;
        tex.wrapMode = TextureWrapMode.Repeat;
        for (int y = 0; y < size; y++)
        for (int x = 0; x < size; x++)
        {
            bool grid = (x % 32 == 0 || y % 32 == 0);
            Color col = grid ? lineCol : baseCol;
            // subtle noise
            float n = Mathf.PerlinNoise(x * 0.05f, y * 0.05f) * 0.05f;
            col += n;
            tex.SetPixel(x, y, col);
        }
        tex.Apply();
        return tex;
    }
}
