using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using Unity.Scripting.LifecycleManagement;
using UnityEngine;
using Object = UnityEngine.Object;

namespace StarsPlanetsAndMoons.Editor {
    [NoAutoStaticsCleanup]
    public static class StorybookTownBuilder {
        private const string MODEL_FOLDER = "Assets/Art/Local/Models";
        private const string PREFAB_FOLDER = "Assets/Art/Local/Prefabs";
        private const string MATERIAL_FOLDER = "Assets/Art/Local/Materials";
        private const string TEXTURE_FOLDER = "Assets/Art/Local/Textures";
        private const string TOWN_FOLDER = "Assets/Art/Town";
        private const string LAYOUT_PATH = TOWN_FOLDER + "/TownLayout.json";
        private const string TOWN_GROUND_TEXTURE_PATH = TOWN_FOLDER + "/TownGround.jpg";
        private const string PALETTE_TEXTURE_PATH = TEXTURE_FOLDER + "/StorybookPalette.png";
        private const string LAMP_POOL_TEXTURE_PATH = TOWN_FOLDER + "/LampPool.png";
        private const string GLOW_MATERIAL_PATH = "Assets/Materials/WarmLight.mat";
        private const string GLOW_SOURCE_MATERIAL = "GlowWarm";
        private const string TEMPLATE_MATERIAL = "Storybook_Plaster";
        private const string LANDSCAPE_MATERIAL = "Storybook_Landscape";
        private const string PALETTE_MATERIAL = "FarPalette";
        private const string TOWN_GROUND_MATERIAL = "TownGround";
        private const string LAMP_POOL_MATERIAL = "LampPool";
        private const string TOWN_PROPS_MODEL = "StorybookTownProps";
        private const string TOWN_NIGHT_PREFIX = "TownNight";
        private const string TOWN_ROOT_NAME = "Town";
        private const string ENVIRONMENT_PATH = "LocalRoot/Environment";
        private const string TINT_SUFFIX = "_Alt";
        private const string MIDDLE_LOD_SUFFIX = "_Mid";
        private const string FAR_LOD_SUFFIX = "_LOD1";
        private const string GLOW_SUFFIX = "_NightGlow";
        private const float NEAR_LOD_HEIGHT = 0.3f;
        private const float MIDDLE_LOD_HEIGHT = 0.14f;
        private const float FAR_LOD_HEIGHT = 0.003f;
        private const float TWO_LOD_NEAR_HEIGHT = 0.14f;
        private const float CAR_NEAR_HEIGHT = 0.06f;
        private const float CAR_FAR_HEIGHT = 0.004f;
        private const string CAR_PREFAB = "StorybookCar";
        private const string FAR_CAR_MODEL = "StorybookCarFar";
        private const float PROPS_CULL_HEIGHT = 0.25f;
        private const float BOUNDARIES_CULL_HEIGHT = 0.1f;
        private const float TOWN_GROUND_METRES = 640f;
        private const float GROUND_DETAIL_METRES = 6f;

        private static readonly string[] TEXTURED_MATERIALS = { "Awning", "AwningGreen", "AwningBlue", "Flint", "Water", "Thatch" };
        private static readonly string[] LANDMARK_MODELS = { "StorybookChurch", "StorybookParade", "StorybookInn" };
        private static readonly Dictionary<string, string> LOD_PREFABS = new Dictionary<string, string> {
            { "StorybookHouseA", "HouseA" },
            { "StorybookHouseB", "HouseB" },
            { "StorybookHouseC", "HouseC" },
            { "StorybookHouseD", "HouseD" },
            { "StorybookOak", "Oak" },
        };
        private static readonly Dictionary<string, string> TINT_VARIANTS = new Dictionary<string, string> {
            { "StorybookHouseAAlt", "HouseA" },
            { "StorybookHouseBAlt", "HouseB" },
            { "StorybookHouseCAlt", "HouseC" },
            { "StorybookHouseDAlt", "HouseD" },
            { "StorybookOakBlossom", "Oak" },
        };
        private static readonly Dictionary<string, float> SMOOTHNESS = new Dictionary<string, float> {
            { "Water", 0.75f },
            { "Flint", 0.18f },
        };

        [Serializable]
        private class TownLayout {
            public Placement[] placements;
        }

        [Serializable]
        private class Placement {
            public string group;
            public string prefab;
            public float x;
            public float z;
            public float yaw;
            public float scale;
            public bool lit;
        }

        [MenuItem("Stars, Planets and Moons/Town/Configure Town Assets")]
        public static void ConfigureAssets() {
            ConfigureTextures();
            CreateMaterials();
            RemapModelMaterials();
            BuildLandmarkPrefabs();
            BuildTownPropsPrefab();
            BuildParkedCarPrefabs();
            ConfigureLods();
            AssetDatabase.SaveAssets();
            Debug.Log("Storybook town assets configured.");
        }

        [MenuItem("Stars, Planets and Moons/Town/Apply Town Layout")]
        public static void ApplyLayout() {
            TextAsset layoutAsset = AssetDatabase.LoadAssetAtPath<TextAsset>(LAYOUT_PATH);
            if (layoutAsset == null) {
                Debug.LogError("Town layout not found at " + LAYOUT_PATH + ". Run Art/make_town_layout.py first.");
                return;
            }
            TownLayout layout = JsonUtility.FromJson<TownLayout>(layoutAsset.text);
            Transform environment = FindSceneTransform(ENVIRONMENT_PATH);
            LocalView localView = Object.FindAnyObjectByType<LocalView>(FindObjectsInactive.Include);
            if (environment == null || localView == null) {
                Debug.LogError("Open the HomeEarthNight scene before applying the town layout.");
                return;
            }

            Transform existing = environment.Find(TOWN_ROOT_NAME);
            if (existing != null) {
                Object.DestroyImmediate(existing.gameObject);
            }
            Transform town = new GameObject(TOWN_ROOT_NAME).transform;
            town.SetParent(environment, false);

            List<GameObject> townNightObjects = new List<GameObject>();
            Dictionary<string, Transform> groups = new Dictionary<string, Transform>();
            Dictionary<string, int> counts = new Dictionary<string, int>();
            foreach (Placement placement in layout.placements) {
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PREFAB_FOLDER + "/" + placement.prefab + ".prefab");
                if (prefab == null) {
                    Debug.LogError("Town layout prefab missing: " + placement.prefab);
                    continue;
                }
                if (!groups.TryGetValue(placement.group, out Transform group)) {
                    group = new GameObject(placement.group).transform;
                    group.SetParent(town, false);
                    groups[placement.group] = group;
                }
                counts.TryGetValue(placement.prefab, out int count);
                counts[placement.prefab] = count + 1;

                GameObject instance = (GameObject)PrefabUtility.InstantiatePrefab(prefab, group);
                instance.name = placement.prefab.Replace("Storybook", string.Empty) + "_" + count;
                instance.transform.localPosition = new Vector3(placement.x, 0f, placement.z);
                instance.transform.localRotation = Quaternion.Euler(0f, placement.yaw, 0f);
                instance.transform.localScale = Vector3.one * placement.scale;
                if (placement.lit) {
                    GameObject glow = FindGlow(instance);
                    if (glow != null) {
                        glow.SetActive(false);
                        townNightObjects.Add(glow);
                    }
                }
            }

            GameObject propsPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(PREFAB_FOLDER + "/" + TOWN_PROPS_MODEL + ".prefab");
            if (propsPrefab != null) {
                GameObject props = (GameObject)PrefabUtility.InstantiatePrefab(propsPrefab, town);
                foreach (Transform child in props.transform) {
                    if (child.name.StartsWith(TOWN_NIGHT_PREFIX)) {
                        child.gameObject.SetActive(false);
                        townNightObjects.Add(child.gameObject);
                    }
                }
            }

            UpdateNightObjects(localView, town, townNightObjects);
            EditorSceneManager.MarkSceneDirty(environment.gameObject.scene);
            Debug.Log("Town layout applied: " + layout.placements.Length + " placements, " + townNightObjects.Count + " night lights.");
        }

        private static void ConfigureTextures() {
            foreach (string name in TEXTURED_MATERIALS) {
                ConfigureTexture(TEXTURE_FOLDER + "/" + name + "_Normal.png", importer => importer.textureType = TextureImporterType.NormalMap);
            }
            ConfigureTexture(PALETTE_TEXTURE_PATH, importer => {
                importer.filterMode = FilterMode.Point;
                importer.mipmapEnabled = false;
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.textureCompression = TextureImporterCompression.Uncompressed;
            });
            ConfigureTexture(LAMP_POOL_TEXTURE_PATH, importer => {
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.textureCompression = TextureImporterCompression.Uncompressed;
            });
            ConfigureTexture(TOWN_GROUND_TEXTURE_PATH, importer => {
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.maxTextureSize = 2048;
                importer.anisoLevel = 4;
            });
        }

        private static void ConfigureTexture(string path, Action<TextureImporter> configure) {
            TextureImporter importer = AssetImporter.GetAtPath(path) as TextureImporter;
            if (importer == null) {
                Debug.LogWarning("Texture not found: " + path);
                return;
            }
            configure(importer);
            importer.SaveAndReimport();
        }

        private static void CreateMaterials() {
            Material template = LoadMaterial(TEMPLATE_MATERIAL);
            foreach (string name in TEXTURED_MATERIALS) {
                Material material = FindOrCreateMaterial(name, template);
                SetMaps(material, LoadTexture(TEXTURE_FOLDER + "/" + name + "_Albedo.jpg"), LoadTexture(TEXTURE_FOLDER + "/" + name + "_Normal.png"));
                material.SetFloat("_Smoothness", SMOOTHNESS.TryGetValue(name, out float smoothness) ? smoothness : 0.08f);
                EditorUtility.SetDirty(material);
            }

            Material palette = FindOrCreateMaterial(PALETTE_MATERIAL, template);
            SetMaps(palette, LoadTexture(PALETTE_TEXTURE_PATH), null);
            palette.SetFloat("_Smoothness", 0.05f);
            EditorUtility.SetDirty(palette);

            Material ground = FindOrCreateMaterial(TOWN_GROUND_MATERIAL, LoadMaterial(LANDSCAPE_MATERIAL));
            Texture2D groundTexture = LoadTexture(TOWN_GROUND_TEXTURE_PATH);
            ground.SetTexture("_BaseMap", groundTexture);
            ground.SetTexture("_MainTex", groundTexture);
            Vector2 detailTiling = Vector2.one * (TOWN_GROUND_METRES / GROUND_DETAIL_METRES);
            ground.SetTextureScale("_DetailAlbedoMap", detailTiling);
            ground.SetTextureScale("_DetailNormalMap", detailTiling);
            EditorUtility.SetDirty(ground);

            Material pool = FindOrCreateMaterial(LAMP_POOL_MATERIAL, new Material(Shader.Find("Universal Render Pipeline/Unlit")));
            Texture2D poolTexture = LoadTexture(LAMP_POOL_TEXTURE_PATH);
            pool.SetTexture("_BaseMap", poolTexture);
            pool.SetTexture("_MainTex", poolTexture);
            pool.SetColor("_BaseColor", new Color(0.55f, 0.36f, 0.16f, 1f));
            pool.SetFloat("_Surface", 1f);
            pool.SetFloat("_Blend", 1f);
            pool.SetFloat("_SrcBlend", (float)UnityEngine.Rendering.BlendMode.One);
            pool.SetFloat("_DstBlend", (float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            pool.SetFloat("_SrcBlendAlpha", (float)UnityEngine.Rendering.BlendMode.One);
            pool.SetFloat("_DstBlendAlpha", (float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            pool.EnableKeyword("_ALPHAPREMULTIPLY_ON");
            pool.SetFloat("_ZWrite", 0f);
            pool.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            pool.SetOverrideTag("RenderType", "Transparent");
            pool.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;
            EditorUtility.SetDirty(pool);
        }

        private static Material FindOrCreateMaterial(string name, Material template) {
            string path = MATERIAL_FOLDER + "/Storybook_" + name + ".mat";
            Material material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material != null) {
                return material;
            }
            material = new Material(template) { name = "Storybook_" + name };
            AssetDatabase.CreateAsset(material, path);
            return material;
        }

        private static void SetMaps(Material material, Texture2D albedo, Texture2D normal) {
            material.SetColor("_BaseColor", Color.white);
            material.SetTexture("_BaseMap", albedo);
            material.SetTexture("_MainTex", albedo);
            material.SetTexture("_BumpMap", normal);
            if (normal != null) {
                material.EnableKeyword("_NORMALMAP");
            } else {
                material.DisableKeyword("_NORMALMAP");
            }
        }

        private static Material LoadMaterial(string name) {
            return AssetDatabase.LoadAssetAtPath<Material>(MATERIAL_FOLDER + "/" + name + ".mat");
        }

        private static Texture2D LoadTexture(string path) {
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        private static void RemapModelMaterials() {
            Material glow = AssetDatabase.LoadAssetAtPath<Material>(GLOW_MATERIAL_PATH);
            foreach (string guid in AssetDatabase.FindAssets("Storybook t:Model", new[] { MODEL_FOLDER })) {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                ModelImporter importer = AssetImporter.GetAtPath(path) as ModelImporter;
                if (importer == null) {
                    continue;
                }
                bool changed = false;
                if (importer.materialImportMode != ModelImporterMaterialImportMode.ImportStandard) {
                    importer.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
                    importer.materialLocation = ModelImporterMaterialLocation.InPrefab;
                    importer.importCameras = false;
                    importer.importLights = false;
                    importer.importAnimation = false;
                    importer.animationType = ModelImporterAnimationType.None;
                    changed = true;
                }
                foreach (Material embedded in AssetDatabase.LoadAllAssetsAtPath(path).OfType<Material>()) {
                    Material target = embedded.name == GLOW_SOURCE_MATERIAL ? glow : LoadMaterial("Storybook_" + embedded.name);
                    if (target == null) {
                        Debug.LogWarning(path + " uses material " + embedded.name + " with no Storybook material to remap to.");
                        continue;
                    }
                    importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), embedded.name), target);
                    changed = true;
                }
                if (changed) {
                    importer.SaveAndReimport();
                }
            }
        }

        private static void BuildLandmarkPrefabs() {
            foreach (string modelName in LANDMARK_MODELS) {
                GameObject model = AssetDatabase.LoadAssetAtPath<GameObject>(MODEL_FOLDER + "/" + modelName + ".fbx");
                if (model == null) {
                    Debug.LogWarning("Landmark model missing: " + modelName);
                    continue;
                }
                string partName = modelName.Replace("Storybook", string.Empty);
                GameObject root = new GameObject(modelName);
                GameObject instance = (GameObject)PrefabUtility.InstantiatePrefab(model, root.transform);
                instance.name = "Model";
                LODGroup lodGroup = root.AddComponent<LODGroup>();
                AssignLods(root.transform, lodGroup, partName, false);
                instance.transform.Find(partName + GLOW_SUFFIX).gameObject.SetActive(false);
                PrefabUtility.SaveAsPrefabAsset(root, PREFAB_FOLDER + "/" + modelName + ".prefab");
                Object.DestroyImmediate(root);
            }
        }

        private static void BuildTownPropsPrefab() {
            GameObject model = AssetDatabase.LoadAssetAtPath<GameObject>(MODEL_FOLDER + "/" + TOWN_PROPS_MODEL + ".fbx");
            if (model == null) {
                Debug.LogWarning("Town props model missing.");
                return;
            }
            GameObject root = (GameObject)PrefabUtility.InstantiatePrefab(model);
            foreach (Transform child in root.transform) {
                if (child.name.StartsWith(TOWN_NIGHT_PREFIX)) {
                    child.gameObject.SetActive(false);
                    continue;
                }
                Renderer renderer = child.GetComponent<Renderer>();
                if (renderer == null) {
                    continue;
                }
                float cullHeight = child.name.StartsWith("TownBounds") ? BOUNDARIES_CULL_HEIGHT : PROPS_CULL_HEIGHT;
                LODGroup lodGroup = child.gameObject.AddComponent<LODGroup>();
                lodGroup.fadeMode = LODFadeMode.None;
                lodGroup.SetLODs(new[] { new LOD(cullHeight, new[] { renderer }) });
                lodGroup.RecalculateBounds();
            }
            PrefabUtility.SaveAsPrefabAsset(root, PREFAB_FOLDER + "/" + TOWN_PROPS_MODEL + ".prefab");
            Object.DestroyImmediate(root);
        }

        private static void BuildParkedCarPrefabs() {
            BuildParkedCarPrefab("StorybookParkedCar", "CarFar", null);
            BuildParkedCarPrefab("StorybookParkedCarBlue", "CarFar_Blue", "CarPaintBlue");
        }

        private static void BuildParkedCarPrefab(string prefabName, string farObject, string paint) {
            GameObject car = AssetDatabase.LoadAssetAtPath<GameObject>(PREFAB_FOLDER + "/" + CAR_PREFAB + ".prefab");
            GameObject farModel = AssetDatabase.LoadAssetAtPath<GameObject>(MODEL_FOLDER + "/" + FAR_CAR_MODEL + ".fbx");
            if (car == null || farModel == null) {
                Debug.LogWarning("Car models missing for " + prefabName);
                return;
            }
            GameObject root = new GameObject(prefabName);
            GameObject near = (GameObject)PrefabUtility.InstantiatePrefab(car, root.transform);
            near.name = "Car";
            if (paint != null) {
                Repaint(near, paint);
            }
            GameObject far = (GameObject)PrefabUtility.InstantiatePrefab(farModel, root.transform);
            far.name = "Far";
            Renderer farRenderer = null;
            foreach (Transform child in far.transform) {
                bool selected = child.name == farObject;
                child.gameObject.SetActive(selected);
                if (selected) {
                    farRenderer = child.GetComponent<Renderer>();
                }
            }
            LODGroup lodGroup = root.AddComponent<LODGroup>();
            lodGroup.fadeMode = LODFadeMode.None;
            lodGroup.SetLODs(new[] { new LOD(CAR_NEAR_HEIGHT, near.GetComponentsInChildren<Renderer>()), new LOD(CAR_FAR_HEIGHT, new[] { farRenderer }) });
            lodGroup.RecalculateBounds();
            PrefabUtility.SaveAsPrefabAsset(root, PREFAB_FOLDER + "/" + prefabName + ".prefab");
            Object.DestroyImmediate(root);
        }

        private static void ConfigureLods() {
            foreach (KeyValuePair<string, string> prefab in LOD_PREFABS) {
                ConfigurePrefabLods(PREFAB_FOLDER + "/" + prefab.Key + ".prefab", prefab.Value, false);
            }
            foreach (KeyValuePair<string, string> variant in TINT_VARIANTS) {
                ConfigurePrefabLods(PREFAB_FOLDER + "/" + variant.Key + ".prefab", variant.Value, true);
            }
        }

        private static void ConfigurePrefabLods(string prefabPath, string partName, bool tinted) {
            GameObject contents = PrefabUtility.LoadPrefabContents(prefabPath);
            LODGroup lodGroup = contents.GetComponent<LODGroup>();
            if (lodGroup == null) {
                Debug.LogWarning("No LODGroup in " + prefabPath);
            } else {
                AssignLods(contents.transform, lodGroup, partName, tinted);
                PrefabUtility.SaveAsPrefabAsset(contents, prefabPath);
            }
            PrefabUtility.UnloadPrefabContents(contents);
        }

        private static void AssignLods(Transform root, LODGroup lodGroup, string partName, bool tinted) {
            RevertOverrides(FindRenderer(root, partName + MIDDLE_LOD_SUFFIX));
            RevertOverrides(FindRenderer(root, partName + FAR_LOD_SUFFIX));
            Renderer near = FindRenderer(root, partName);
            Renderer middle = SelectTint(root, partName + MIDDLE_LOD_SUFFIX, tinted);
            Renderer far = SelectTint(root, partName + FAR_LOD_SUFFIX, tinted);
            LOD[] existing = lodGroup.GetLODs();
            List<LOD> lods = new List<LOD>();
            if (middle != null) {
                lods.Add(new LOD(NEAR_LOD_HEIGHT, new[] { near }));
                lods.Add(new LOD(MIDDLE_LOD_HEIGHT, new[] { middle }));
                lods.Add(new LOD(FAR_LOD_HEIGHT, new[] { far }));
            } else if (existing.Length == 2) {
                lods.Add(new LOD(existing[0].screenRelativeTransitionHeight, new[] { near }));
                lods.Add(new LOD(existing[1].screenRelativeTransitionHeight, new[] { far }));
            } else {
                lods.Add(new LOD(TWO_LOD_NEAR_HEIGHT, new[] { near }));
                lods.Add(new LOD(FAR_LOD_HEIGHT, new[] { far }));
            }
            lodGroup.fadeMode = LODFadeMode.None;
            lodGroup.SetLODs(lods.ToArray());
            lodGroup.RecalculateBounds();
        }

        private static Renderer SelectTint(Transform root, string name, bool tinted) {
            Renderer plain = FindRenderer(root, name);
            Renderer alternative = FindRenderer(root, name + TINT_SUFFIX);
            if (plain == null) {
                return null;
            }
            if (alternative == null) {
                return plain;
            }
            plain.gameObject.SetActive(!tinted);
            alternative.gameObject.SetActive(tinted);
            return tinted ? alternative : plain;
        }

        private static void RevertOverrides(Renderer renderer) {
            if (renderer != null && PrefabUtility.IsPartOfPrefabInstance(renderer)) {
                PrefabUtility.RevertObjectOverride(renderer, InteractionMode.AutomatedAction);
            }
        }

        private static Renderer FindRenderer(Transform root, string name) {
            Transform found = FindDeep(root, name);
            return found == null ? null : found.GetComponent<Renderer>();
        }

        private static void Repaint(GameObject instance, string paint) {
            Material from = LoadMaterial("Storybook_CarPaint");
            Material to = LoadMaterial("Storybook_" + paint);
            if (from == null || to == null) {
                return;
            }
            foreach (Renderer renderer in instance.GetComponentsInChildren<Renderer>(true)) {
                Material[] shared = renderer.sharedMaterials;
                bool changed = false;
                for (int slot = 0; slot < shared.Length; slot++) {
                    if (shared[slot] == from) {
                        shared[slot] = to;
                        changed = true;
                    }
                }
                if (changed) {
                    renderer.sharedMaterials = shared;
                }
            }
        }

        private static GameObject FindGlow(GameObject instance) {
            foreach (Transform child in instance.GetComponentsInChildren<Transform>(true)) {
                if (child.name.EndsWith(GLOW_SUFFIX)) {
                    return child.gameObject;
                }
            }
            return null;
        }

        private static Transform FindDeep(Transform root, string name) {
            foreach (Transform child in root.GetComponentsInChildren<Transform>(true)) {
                if (child.name == name) {
                    return child;
                }
            }
            return null;
        }

        private static Transform FindSceneTransform(string path) {
            string[] parts = path.Split('/');
            foreach (GameObject root in EditorSceneManager.GetActiveScene().GetRootGameObjects()) {
                if (root.name == parts[0]) {
                    return parts.Length == 1 ? root.transform : root.transform.Find(string.Join("/", parts.Skip(1)));
                }
            }
            return null;
        }

        private static void UpdateNightObjects(LocalView localView, Transform town, List<GameObject> townNightObjects) {
            SerializedObject serializedView = new SerializedObject(localView);
            SerializedProperty array = serializedView.FindProperty("nightObjects");
            List<GameObject> kept = new List<GameObject>();
            for (int index = 0; index < array.arraySize; index++) {
                GameObject entry = array.GetArrayElementAtIndex(index).objectReferenceValue as GameObject;
                if (entry != null && !entry.transform.IsChildOf(town)) {
                    kept.Add(entry);
                }
            }
            kept.AddRange(townNightObjects);
            array.arraySize = kept.Count;
            for (int index = 0; index < kept.Count; index++) {
                array.GetArrayElementAtIndex(index).objectReferenceValue = kept[index];
            }
            serializedView.ApplyModifiedPropertiesWithoutUndo();
        }
    }
}
