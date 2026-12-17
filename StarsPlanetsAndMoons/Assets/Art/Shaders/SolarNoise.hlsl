#ifndef STARS_PLANETS_AND_MOONS_SOLAR_NOISE_INCLUDED
#define STARS_PLANETS_AND_MOONS_SOLAR_NOISE_INCLUDED

float SolarHash(float3 position)
{
    position = frac(position * 0.3183099 + 0.1);
    position *= 17.0;
    return frac(position.x * position.y * position.z * (position.x + position.y + position.z));
}

float SolarNoise(float3 position)
{
    float3 cell = floor(position);
    float3 fraction = frac(position);
    fraction = fraction * fraction * (3.0 - 2.0 * fraction);
    float near = lerp(lerp(SolarHash(cell), SolarHash(cell + float3(1, 0, 0)), fraction.x),
                      lerp(SolarHash(cell + float3(0, 1, 0)), SolarHash(cell + float3(1, 1, 0)), fraction.x), fraction.y);
    float far = lerp(lerp(SolarHash(cell + float3(0, 0, 1)), SolarHash(cell + float3(1, 0, 1)), fraction.x),
                     lerp(SolarHash(cell + float3(0, 1, 1)), SolarHash(cell + float3(1, 1, 1)), fraction.x), fraction.y);
    return lerp(near, far, fraction.z);
}

float SolarFbm(float3 position, int octaves)
{
    float total = 0.0;
    float amplitude = 0.5;
    float weight = 0.0;
    [unroll(4)]
    for (int octave = 0; octave < octaves; octave++)
    {
        total += SolarNoise(position) * amplitude;
        weight += amplitude;
        amplitude *= 0.5;
        position = position * 2.03 + 17.1;
    }
    return total / weight;
}

#endif
