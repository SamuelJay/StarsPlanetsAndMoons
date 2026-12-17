using UnityEditor;
using UnityEditor.SceneManagement;
using Unity.Scripting.LifecycleManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.UI;

namespace StarsPlanetsAndMoons.Editor {
    [NoAutoStaticsCleanup]
    public static class StorybookAtmosphereBuilder {
        private const string CLOUD_TEXTURE_PATH = "Assets/Art/Sky/CloudNoise.png";
        private const string WISP_TEXTURE_PATH = "Assets/Art/Sky/CloudWisps.png";
        private const string STAR_MAP_PATH = "Assets/Art/Earth/StarField.jpg";
        private const string SKY_MATERIAL_PATH = "Assets/Materials/StorybookSky.mat";
        private const string CLOUD_DECK_MATERIAL_PATH = "Assets/Materials/CloudDeck.mat";
        private const string SKY_SHADER = "StarsPlanetsAndMoons/StorybookSky";
        private const string CLOUD_DECK_SHADER = "StarsPlanetsAndMoons/CloudDeck";
        private const string ENVIRONMENT_NAME = "Environment";
        private const string CLOUD_DECK_NAME = "CloudDeck";
        private const string CLOUD_LAYER_NAME = "CloudLayer";
        private const string VEIL_NAME = "CloudFade";
        private const string WISP_NAME = "CloudWisps";
        private const string HAZE_NAME = "UpperHaze";
        private const string ATMOSPHERE_NAME = "Atmosphere";
        private const float CLOUD_DECK_SIZE = 9000f;
        private const int WISP_LAYERS = 2;

        private static readonly float[] cloudLayerHeights = { 950f, 1250f, 1550f };

        [MenuItem("Stars, Planets and Moons/Atmosphere/Apply Atmosphere Rig")]
        public static void ApplyRig() {
            LocalView localView = Object.FindAnyObjectByType<LocalView>(FindObjectsInactive.Include);
            JourneyCamera journey = Object.FindAnyObjectByType<JourneyCamera>(FindObjectsInactive.Include);
            SolarSimulation simulation = Object.FindAnyObjectByType<SolarSimulation>(FindObjectsInactive.Include);
            Canvas hud = Object.FindAnyObjectByType<Canvas>(FindObjectsInactive.Include);
            Transform environment = localView == null ? null : localView.transform.Find(ENVIRONMENT_NAME);
            Transform veil = hud == null ? null : hud.transform.Find(VEIL_NAME);
            if (environment == null || journey == null || simulation == null || veil == null) {
                Debug.LogError("Open the HomeEarthNight scene (LocalRoot/Environment, Journey, Simulation and HUD/CloudFade) before applying the atmosphere rig.");
                return;
            }

            Texture2D cloudTexture = ConfigureCloudTexture(CLOUD_TEXTURE_PATH);
            Texture2D wispTexture = ConfigureCloudTexture(WISP_TEXTURE_PATH);
            Material sky = FindOrCreateMaterial(SKY_MATERIAL_PATH, SKY_SHADER);
            sky.SetTexture("_StarMap", AssetDatabase.LoadAssetAtPath<Texture2D>(STAR_MAP_PATH));
            Material deck = FindOrCreateMaterial(CLOUD_DECK_MATERIAL_PATH, CLOUD_DECK_SHADER);
            deck.SetTexture("_CloudMap", cloudTexture);
            EditorUtility.SetDirty(sky);
            EditorUtility.SetDirty(deck);
            RenderSettings.skybox = sky;

            GameObject cloudDeck = BuildCloudDeck(environment, deck);
            RawImage[] wisps = BuildWisps(veil, wispTexture);
            Image haze = BuildHaze(hud.transform);
            AtmosphereView view = FindOrCreateView();

            SerializedObject settings = new SerializedObject(view);
            settings.FindProperty("simulation").objectReferenceValue = simulation;
            settings.FindProperty("journey").objectReferenceValue = journey;
            settings.FindProperty("localView").objectReferenceValue = localView;
            settings.FindProperty("viewCamera").objectReferenceValue = new SerializedObject(journey).FindProperty("viewCamera").objectReferenceValue;
            settings.FindProperty("cloudDeck").objectReferenceValue = cloudDeck;
            settings.FindProperty("veil").objectReferenceValue = veil.gameObject;
            settings.FindProperty("veilBase").objectReferenceValue = veil.GetComponent<Graphic>();
            SerializedProperty wispArray = settings.FindProperty("veilWisps");
            wispArray.arraySize = wisps.Length;
            for (int wispIndex = 0; wispIndex < wisps.Length; wispIndex++) {
                wispArray.GetArrayElementAtIndex(wispIndex).objectReferenceValue = wisps[wispIndex];
            }
            settings.FindProperty("haze").objectReferenceValue = haze;
            settings.ApplyModifiedPropertiesWithoutUndo();

            EditorSceneManager.MarkSceneDirty(environment.gameObject.scene);
            AssetDatabase.SaveAssets();
            Debug.Log("Atmosphere rig applied: Storybook sky, " + cloudLayerHeights.Length + " cloud layers, " + wisps.Length + " veil wisp layers.");
        }

        private static Texture2D ConfigureCloudTexture(string path) {
            TextureImporter importer = AssetImporter.GetAtPath(path) as TextureImporter;
            if (importer == null) {
                Debug.LogError("Cloud texture missing at " + path + ". Run Art/make_sky_textures.py first.");
                return null;
            }
            importer.wrapMode = TextureWrapMode.Repeat;
            importer.alphaIsTransparency = false;
            importer.mipmapEnabled = true;
            importer.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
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

        private static GameObject BuildCloudDeck(Transform environment, Material deck) {
            Transform existing = environment.Find(CLOUD_DECK_NAME);
            if (existing != null) {
                Object.DestroyImmediate(existing.gameObject);
            }
            GameObject root = new GameObject(CLOUD_DECK_NAME);
            root.transform.SetParent(environment, false);
            Mesh quad = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            foreach (float height in cloudLayerHeights) {
                GameObject layer = new GameObject(CLOUD_LAYER_NAME);
                layer.transform.SetParent(root.transform, false);
                layer.transform.SetLocalPositionAndRotation(new Vector3(0f, height, 0f), Quaternion.Euler(90f, 0f, 0f));
                layer.transform.localScale = new Vector3(CLOUD_DECK_SIZE, CLOUD_DECK_SIZE, 1f);
                layer.AddComponent<MeshFilter>().sharedMesh = quad;
                MeshRenderer renderer = layer.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = deck;
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = false;
                renderer.lightProbeUsage = LightProbeUsage.Off;
                renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
            }
            root.SetActive(false);
            return root;
        }

        private static RawImage[] BuildWisps(Transform veil, Texture2D cloudTexture) {
            for (int childIndex = veil.childCount - 1; childIndex >= 0; childIndex--) {
                Object.DestroyImmediate(veil.GetChild(childIndex).gameObject);
            }
            CanvasGroup group = veil.GetComponent<CanvasGroup>();
            if (group != null) {
                group.alpha = 1f;
            }
            RawImage[] wisps = new RawImage[WISP_LAYERS];
            for (int wispIndex = 0; wispIndex < WISP_LAYERS; wispIndex++) {
                GameObject wisp = new GameObject(WISP_NAME, typeof(RectTransform));
                wisp.transform.SetParent(veil, false);
                Stretch(wisp.GetComponent<RectTransform>());
                RawImage image = wisp.AddComponent<RawImage>();
                image.texture = cloudTexture;
                image.raycastTarget = false;
                wisps[wispIndex] = image;
            }
            veil.gameObject.SetActive(false);
            return wisps;
        }

        private static Image BuildHaze(Transform hud) {
            Transform existing = hud.Find(HAZE_NAME);
            if (existing != null) {
                Object.DestroyImmediate(existing.gameObject);
            }
            GameObject haze = new GameObject(HAZE_NAME, typeof(RectTransform));
            haze.transform.SetParent(hud, false);
            haze.transform.SetAsFirstSibling();
            Stretch(haze.GetComponent<RectTransform>());
            Image image = haze.AddComponent<Image>();
            image.raycastTarget = false;
            haze.SetActive(false);
            return image;
        }

        private static AtmosphereView FindOrCreateView() {
            AtmosphereView view = Object.FindAnyObjectByType<AtmosphereView>(FindObjectsInactive.Include);
            if (view != null) {
                return view;
            }
            return new GameObject(ATMOSPHERE_NAME).AddComponent<AtmosphereView>();
        }

        private static void Stretch(RectTransform rect) {
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
        }
    }
}
