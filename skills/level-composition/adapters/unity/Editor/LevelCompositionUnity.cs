// Unity editor adapter for the level-composition audit.
//
// Menu:   Tools > Level Composition > Export Scene JSON...
//         Tools > Level Composition > Apply Fixed JSON...
// Batch:  Unity -batchmode -quit -projectPath <proj> \
//           -executeMethod LevelComposition.LevelCompositionUnity.ExportBatch \
//           -lcScene Assets/Scenes/Level.unity -lcOut Temp/level.json
//         Unity -batchmode -quit -projectPath <proj> \
//           -executeMethod LevelComposition.LevelCompositionUnity.ApplyBatch \
//           -lcScene Assets/Scenes/Level.unity -lcIn Temp/level.fixed.json
//
// Exports every GameObject with a LayoutTag in the open scenes (or under the
// selected root, when one is selected) in world space: position, eulerAngles,
// lossyScale and combined renderer bounds. Apply sets world position and
// rotation by hierarchy path and records Undo.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace LevelComposition
{
    public static class LevelCompositionUnity
    {
        const string Format = "level-composition/1";

        [MenuItem("Tools/Level Composition/Export Scene JSON...")]
        static void ExportMenu()
        {
            string path = EditorUtility.SaveFilePanel("Export layout", "", "level.json", "json");
            if (!string.IsNullOrEmpty(path))
                Export(path, Selection.activeTransform);
        }

        [MenuItem("Tools/Level Composition/Apply Fixed JSON...")]
        static void ApplyMenu()
        {
            string path = EditorUtility.OpenFilePanel("Apply fixed layout", "", "json");
            if (!string.IsNullOrEmpty(path))
                Apply(path);
        }

        public static void ExportBatch()
        {
            OpenSceneArg();
            Export(Arg("-lcOut") ?? "level.json", null);
        }

        public static void ApplyBatch()
        {
            OpenSceneArg();
            string input = Arg("-lcIn");
            if (input == null)
                throw new ArgumentException("ApplyBatch needs -lcIn <fixed.json>");
            Apply(input);
            EditorSceneManager.SaveOpenScenes();
        }

        // ------------------------------------------------------------------
        public static void Export(string path, Transform root)
        {
            var tags = new List<LayoutTag>();
            if (root != null)
                tags.AddRange(root.GetComponentsInChildren<LayoutTag>(true));
            else
                for (int i = 0; i < SceneManager.sceneCount; i++)
                    foreach (var go in SceneManager.GetSceneAt(i).GetRootGameObjects())
                        tags.AddRange(go.GetComponentsInChildren<LayoutTag>(true));

            var objects = new List<string>();
            string layout = null, arrival = null;
            var seen = new HashSet<string>();
            foreach (var t in tags)
            {
                Transform tr = t.transform;
                if (t.role == "layout")
                {
                    layout = "{\"origin\": " + Vec(tr.position) + ", \"forward\": " + Vec(tr.forward)
                             + ", \"grid\": " + Num(t.grid) + ", \"rotation_step\": " + Num(t.rotationStep) + "}";
                    continue;
                }
                if (t.role == "arrival")
                {
                    arrival = "{\"position\": " + Vec(tr.position) + ", \"forward\": " + Vec(tr.forward) + "}";
                    continue;
                }
                string id = PathOf(tr);
                if (!seen.Add(id))
                    Debug.LogWarning("Level Composition: duplicate hierarchy path " + id + "; rename it so apply can find it.");
                Bounds b = WorldBounds(tr);
                var sb = new StringBuilder();
                sb.Append("{\"id\": ").Append(Str(id))
                  .Append(", \"name\": ").Append(Str(tr.name))
                  .Append(", \"position\": ").Append(Vec(tr.position))
                  .Append(", \"rotation\": ").Append(Vec(tr.eulerAngles))
                  .Append(", \"scale\": ").Append(Vec(tr.lossyScale))
                  .Append(", \"bounds\": {\"min\": ").Append(Vec(b.min))
                  .Append(", \"max\": ").Append(Vec(b.max)).Append("}")
                  .Append(", \"tags\": ").Append(Tags(t)).Append("}");
                objects.Add(sb.ToString());
            }

            var doc = new StringBuilder();
            doc.Append("{\n  \"format\": \"").Append(Format).Append("\",\n  \"frame\": \"unity\",\n  \"unit\": \"m\",\n");
            doc.Append("  \"source\": ").Append(Str(SceneManager.GetActiveScene().name)).Append(",\n");
            if (layout != null) doc.Append("  \"layout\": ").Append(layout).Append(",\n");
            else Debug.LogWarning("Level Composition: no LayoutTag with role 'layout'; the audit will use the world origin and +Z.");
            if (arrival != null) doc.Append("  \"arrival\": ").Append(arrival).Append(",\n");
            doc.Append("  \"objects\": [\n    ").Append(string.Join(",\n    ", objects)).Append("\n  ]\n}\n");
            File.WriteAllText(path, doc.ToString());
            Debug.Log("Level Composition: exported " + objects.Count + " objects to " + path);
        }

#pragma warning disable 0649 // filled by JsonUtility
        [Serializable] class FixedObject { public string id; public float[] position; public float[] rotation; }
        [Serializable] class FixedDoc { public string frame; public FixedObject[] objects; }
#pragma warning restore 0649

        public static void Apply(string path)
        {
            var doc = JsonUtility.FromJson<FixedDoc>(File.ReadAllText(path));
            if (doc.frame != "unity")
                throw new InvalidOperationException("File was exported from '" + doc.frame + "', not Unity.");
            var byPath = new Dictionary<string, Transform>();
            for (int i = 0; i < SceneManager.sceneCount; i++)
                foreach (var go in SceneManager.GetSceneAt(i).GetRootGameObjects())
                    foreach (var t in go.GetComponentsInChildren<LayoutTag>(true))
                        byPath[PathOf(t.transform)] = t.transform;
            int applied = 0;
            var missing = new List<string>();
            // parents first: moving a parent moves its children, so a child set
            // before its parent would be moved twice
            var ordered = new List<FixedObject>(doc.objects);
            ordered.Sort((x, y) => x.id.Split('/').Length.CompareTo(y.id.Split('/').Length));
            foreach (var o in ordered)
            {
                Transform tr;
                if (!byPath.TryGetValue(o.id, out tr)) { missing.Add(o.id); continue; }
                Undo.RecordObject(tr, "Apply layout fix");
                tr.SetPositionAndRotation(new Vector3(o.position[0], o.position[1], o.position[2]),
                                          Quaternion.Euler(o.rotation[0], o.rotation[1], o.rotation[2]));
                EditorSceneManager.MarkSceneDirty(tr.gameObject.scene);
                applied++;
            }
            Debug.Log("Level Composition: applied " + applied + " objects from " + path);
            if (missing.Count > 0)
                Debug.LogWarning("Level Composition: not found: " + string.Join(", ", missing));
        }

        // ------------------------------------------------------------------
        static Bounds WorldBounds(Transform tr)
        {
            var rs = tr.GetComponentsInChildren<Renderer>();
            if (rs.Length == 0) return new Bounds(tr.position, Vector3.zero);
            Bounds b = rs[0].bounds;
            for (int i = 1; i < rs.Length; i++) b.Encapsulate(rs[i].bounds);
            return b;
        }

        static string Tags(LayoutTag t)
        {
            var parts = new List<string>();
            if (t.role != "") parts.Add("\"role\": " + Str(t.role));
            if (t.pair != "") parts.Add("\"pair\": " + Str(t.pair));
            if (t.row != "") parts.Add("\"row\": " + Str(t.row));
            if (t.level != "") parts.Add("\"level\": " + Str(t.level));
            if (t.ring != "") parts.Add("\"ring\": " + Str(t.ring));
            if (t.role == "ring")
            {
                if (t.ringRadius > 0f) parts.Add("\"ring_radius\": " + Num(t.ringRadius));
                if (t.ringCount > 0) parts.Add("\"ring_count\": " + t.ringCount.ToString(CultureInfo.InvariantCulture));
                if (t.ringFacing != "" && t.ringFacing != "in") parts.Add("\"ring_facing\": " + Str(t.ringFacing));
                if (t.useRingPhase) parts.Add("\"ring_phase\": " + Num(t.ringPhase));
                if (t.ringAlign != "") parts.Add("\"ring_align\": " + Str(t.ringAlign));
            }
            if (t.floor != "") parts.Add("\"floor\": " + Str(t.floor));
            if (t.subaxis != "") parts.Add("\"subaxis\": " + Str(t.subaxis));
            if (t.restsOn != "") parts.Add("\"on\": " + Str(t.restsOn));
            if (t.align) parts.Add("\"align\": true");
            if (t.top != 0f) parts.Add("\"top\": " + Num(t.top));
            if (t.asymmetric != "") parts.Add("\"asymmetric\": " + Str(t.asymmetric));
            if (t.free) parts.Add("\"free\": true");
            if (!t.gridSnap) parts.Add("\"grid\": false");
            if (t.freeRotation) parts.Add("\"free_rotation\": true");
            if (!t.mirrorYaw) parts.Add("\"mirror_yaw\": false");
            if (t.interact) parts.Add("\"interact\": true");
            if (t.anchor) parts.Add("\"anchor\": true");
            return "{" + string.Join(", ", parts) + "}";
        }

        static string PathOf(Transform t)
        {
            string p = t.name;
            while (t.parent != null) { t = t.parent; p = t.name + "/" + p; }
            return p;
        }

        static string Num(float v) { return v.ToString("0.######", CultureInfo.InvariantCulture); }
        static string Vec(Vector3 v) { return "[" + Num(v.x) + ", " + Num(v.y) + ", " + Num(v.z) + "]"; }

        static string Str(string s)
        {
            var sb = new StringBuilder("\"");
            foreach (char c in s)
            {
                if (c == '"' || c == '\\') sb.Append('\\').Append(c);
                else if (c < ' ') sb.Append("\\u").Append(((int)c).ToString("x4"));
                else sb.Append(c);
            }
            return sb.Append('"').ToString();
        }

        static string Arg(string name)
        {
            var a = Environment.GetCommandLineArgs();
            for (int i = 0; i < a.Length - 1; i++) if (a[i] == name) return a[i + 1];
            return null;
        }

        static void OpenSceneArg()
        {
            string scene = Arg("-lcScene");
            if (scene != null) EditorSceneManager.OpenScene(scene, OpenSceneMode.Single);
        }
    }
}
