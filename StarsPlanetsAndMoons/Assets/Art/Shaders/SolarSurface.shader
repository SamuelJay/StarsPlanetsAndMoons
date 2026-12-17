Shader "StarsPlanetsAndMoons/SolarSurface"
{
    Properties
    {
        [HDR] _CoreColor ("Disc centre", Color) = (2.4, 1.75, 0.85, 1)
        [HDR] _LimbColor ("Limb", Color) = (1.7, 0.6, 0.14, 1)
        _LimbDarkening ("Limb darkening", Range(0, 1)) = 0.55
        _GranuleScale ("Granule scale", Float) = 34
        _GranuleContrast ("Granule contrast", Range(0, 1)) = 0.3
        _GranuleSpeed ("Granule churn speed", Float) = 0.08
        _CellScale ("Supergranule scale", Float) = 7
        _CellContrast ("Supergranule contrast", Range(0, 1)) = 0.12
        _SpotCoverage ("Sunspot coverage", Range(0, 0.4)) = 0.22
        _SpotScale ("Sunspot scale", Float) = 3.2
        _SpotDarkness ("Sunspot darkness", Range(0, 1)) = 0.85
        _SpotLatitude ("Sunspot band latitude", Range(0.05, 0.9)) = 0.55
        _FaculaeBrightness ("Faculae brightness", Range(0, 1)) = 0.25
        _RotationSpeed ("Rotation (degrees per second)", Float) = 0.6
        _Flicker ("Brightness variation", Range(0, 0.3)) = 0.05
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "SolarNoise.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _CoreColor;
                half4 _LimbColor;
                half _LimbDarkening;
                float _GranuleScale;
                half _GranuleContrast;
                float _GranuleSpeed;
                float _CellScale;
                half _CellContrast;
                half _SpotCoverage;
                float _SpotScale;
                half _SpotDarkness;
                half _SpotLatitude;
                half _FaculaeBrightness;
                float _RotationSpeed;
                half _Flicker;
            CBUFFER_END

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 surface : TEXCOORD0;
                float3 normalWS : TEXCOORD1;
                float3 positionWS : TEXCOORD2;
            };

            Varyings vert(Attributes input)
            {
                Varyings output;
                output.positionWS = TransformObjectToWorld(input.positionOS.xyz);
                output.positionCS = TransformWorldToHClip(output.positionWS);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.surface = normalize(input.positionOS.xyz);
                return output;
            }

            half4 frag(Varyings input) : SV_Target
            {
                float time = _Time.y;
                float angle = radians(_RotationSpeed) * time;
                float3 surface = input.surface;
                float3 turning = float3(surface.x * cos(angle) - surface.z * sin(angle), surface.y, surface.x * sin(angle) + surface.z * cos(angle));

                half granules = SolarFbm(turning * _GranuleScale + float3(0, time * _GranuleSpeed, time * _GranuleSpeed * 0.7), 2);
                half cells = SolarFbm(turning * _CellScale + 11.3, 2);
                half brightness = 1 + (granules - 0.5) * 2 * _GranuleContrast + (cells - 0.5) * 2 * _CellContrast;

                half spotField = SolarNoise(turning * _SpotScale + 37.1) * 0.85 + SolarNoise(turning * _SpotScale * 4.1 + 5.3) * 0.15;
                half band = smoothstep(_SpotLatitude, _SpotLatitude * 0.5, abs(turning.y)) * smoothstep(0.02, 0.12, abs(turning.y));
                half spotThreshold = 1 - _SpotCoverage;
                half penumbra = smoothstep(spotThreshold - 0.03, spotThreshold + 0.01, spotField) * band;
                half umbra = smoothstep(spotThreshold + 0.02, spotThreshold + 0.06, spotField) * band;
                half faculae = smoothstep(spotThreshold - 0.12, spotThreshold - 0.03, spotField) * band * (1 - penumbra);

                float3 view = normalize(_WorldSpaceCameraPos - input.positionWS);
                half facing = saturate(dot(normalize(input.normalWS), view));
                half limb = 1 - _LimbDarkening * (1 - sqrt(facing));
                half3 colour = lerp(_LimbColor.rgb, _CoreColor.rgb, sqrt(facing)) * limb;

                brightness *= 1 - penumbra * _SpotDarkness * 0.55 - umbra * _SpotDarkness * 0.4;
                brightness += faculae * _FaculaeBrightness * (1 - facing);
                brightness *= 1 + _Flicker * (sin(time * 0.7) * 0.6 + sin(time * 1.9 + 1.3) * 0.4);
                return half4(colour * max(brightness, 0.02), 1);
            }
            ENDHLSL
        }
    }
}
