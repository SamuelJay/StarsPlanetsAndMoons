using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using Unity.Scripting.LifecycleManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace StarsPlanetsAndMoons.Editor {
    [NoAutoStaticsCleanup]
    public static class StorybookSunBuilder {
        private const string SUN_FOLDER = "Assets/Art/Sun";
        private const string SPHERE_PATH = SUN_FOLDER + "/SunSphere.asset";
        private const string SURFACE_MATERIAL_PATH = "Assets/Materials/SolarSurface.mat";
        private const string CORONA_MATERIAL_PATH = "Assets/Materials/SolarCorona.mat";
        private const string SURFACE_SHADER = "StarsPlanetsAndMoons/SolarSurface";
        private const string CORONA_SHADER = "StarsPlanetsAndMoons/SolarCorona";
        private const string SUN_BODY_NAME = "SunBody";
        private const string SUN_BEAMS_NAME = "SunBeams";
        private const string CORONA_NAME = "Corona";
        private const string EXTENT_PROPERTY = "_Extent";
        private const int SPHERE_LONGITUDES = 96;
        private const int SPHERE_LATITUDES = 48;
        private const float SPHERE_RADIUS = 0.5f;

        [MenuItem("Stars, Planets and Moons/Sun/Apply Sun Look")]
        public static void ApplySunLook() {
            EarthView earthView = Object.FindAnyObjectByType<EarthView>(FindObjectsInactive.Include);
            Transform sunBody = earthView == null ? null : FindDeep(earthView.transform, SUN_BODY_NAME);
            Transform sunBeams = earthView == null ? null : FindDeep(earthView.transform, SUN_BEAMS_NAME);
            if (sunBody == null || sunBeams == null) {
                Debug.LogError("Open the HomeEarthNight scene (PlanetRoot with SunRig/SunBody and SunRig/SunBeams) before applying the Sun look.");
                return;
            }

            Material surface = FindOrCreateMaterial(SURFACE_MATERIAL_PATH, SURFACE_SHADER);
            Material corona = FindOrCreateMaterial(CORONA_MATERIAL_PATH, CORONA_SHADER);
            sunBody.GetComponent<MeshFilter>().sharedMesh = FindOrCreateSphere();
            sunBody.GetComponent<MeshRenderer>().sharedMaterial = surface;
            BuildCorona(sunBody, corona);

            SerializedObject settings = new SerializedObject(earthView);
            settings.FindProperty("sunBeams").objectReferenceValue = sunBeams.gameObject;
            settings.ApplyModifiedPropertiesWithoutUndo();
            sunBeams.gameObject.SetActive(settings.FindProperty("showSunBeams").boolValue);

            EditorSceneManager.MarkSceneDirty(earthView.gameObject.scene);
            AssetDatabase.SaveAssets();
            Debug.Log("Sun look applied: solar surface, corona and prominences; Sun beams " + (sunBeams.gameObject.activeSelf ? "shown." : "hidden (EarthView > Show Sun Beams)."));
        }

        private static void BuildCorona(Transform sunBody, Material material) {
            Transform existing = sunBody.Find(CORONA_NAME);
            if (existing != null) {
                Object.DestroyImmediate(existing.gameObject);
            }
            GameObject corona = new GameObject(CORONA_NAME);
            corona.transform.SetParent(sunBody, false);
            corona.transform.localScale = Vector3.one * material.GetFloat(EXTENT_PROPERTY);
            corona.AddComponent<MeshFilter>().sharedMesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            MeshRenderer renderer = corona.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            renderer.lightProbeUsage = LightProbeUsage.Off;
            renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
        }

        private static Material FindOrCreateMaterial(string path, string shaderName) {
            Material material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material != null) {
                return material;
            }
            material = new Material(Shader.Find(shaderName));
            AssetDatabase.CreateAsset(material, path);
            return material;
        }

        private static Mesh FindOrCreateSphere() {
            Mesh mesh = AssetDatabase.LoadAssetAtPath<Mesh>(SPHERE_PATH);
            if (mesh != null) {
                return mesh;
            }
            Directory.CreateDirectory(SUN_FOLDER);
            List<Vector3> vertices = new List<Vector3>();
            List<int> triangles = new List<int>();
            for (int latitude = 0; latitude <= SPHERE_LATITUDES; latitude++) {
                float polar = Mathf.PI * latitude / SPHERE_LATITUDES;
                for (int longitude = 0; longitude <= SPHERE_LONGITUDES; longitude++) {
                    float azimuth = 2f * Mathf.PI * longitude / SPHERE_LONGITUDES;
                    vertices.Add(new Vector3(Mathf.Sin(polar) * Mathf.Cos(azimuth), Mathf.Cos(polar), Mathf.Sin(polar) * Mathf.Sin(azimuth)) * SPHERE_RADIUS);
                }
            }
            int stride = SPHERE_LONGITUDES + 1;
            for (int latitude = 0; latitude < SPHERE_LATITUDES; latitude++) {
                for (int longitude = 0; longitude < SPHERE_LONGITUDES; longitude++) {
                    int corner = latitude * stride + longitude;
                    triangles.AddRange(new[] { corner, corner + 1, corner + stride, corner + 1, corner + stride + 1, corner + stride });
                }
            }
            mesh = new Mesh { name = "SunSphere" };
            mesh.SetVertices(vertices);
            mesh.SetTriangles(triangles, 0);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            AssetDatabase.CreateAsset(mesh, SPHERE_PATH);
            return mesh;
        }

        private static Transform FindDeep(Transform root, string name) {
            foreach (Transform child in root.GetComponentsInChildren<Transform>(true)) {
                if (child.name == name) {
                    return child;
                }
            }
            return null;
        }
    }
}
