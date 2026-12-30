#version 330 core

in vec3 fragment_color;
in vec3 vertex_positiont;
out vec4 screen_color;

uniform float u_screenWidth;
uniform float u_screenHeight;

uniform vec3 u_cameraPos;
uniform vec3 u_cameraAngle;

uniform mat3 u_rotation_matrix;

uniform int u_pointCount;
uniform samplerBuffer u_points_tex;
uniform samplerBuffer u_star_velocities;

uniform int u_trakedStar;

uniform samplerBuffer u_position_worldlines;
uniform samplerBuffer u_velocity_worldlines;
uniform samplerBuffer u_metadata_worldlines;
uniform int u_numSegments;

uniform float u_lightspeed;
uniform vec3 u_cameravelocity;
uniform float u_currentTime;

float customDot (vec3 a, vec3 b)
{
    //TODO: update
    return dot(a, b);
}

vec3 customNormalize (vec3 a)
{
    //TODO: update
    return normalize(a);
}


float getRadius(int i) {
    vec4 t = texelFetch(u_points_tex, i);
    return t.a;
}

float getGamma(int i) {
    vec4 t = texelFetch(u_star_velocities, i);
    return t.a;
}

vec3 getVhat(int i) {
    vec4 t = texelFetch(u_star_velocities, i);
    return t.xyz;
}

vec3 getPoint(int i) {
    vec4 t = texelFetch(u_points_tex, i);
    vec3 pos = t.xyz;
    float gamma = getGamma(i);
    vec3 vhat = getVhat(i);

    vec3 dparallel = customDot(pos, vhat) * vhat;
    vec3 dperp = pos - dparallel;
    pos = dparallel / gamma + dperp;
    return pos;
}

vec3 calculate_intersection(vec3 worldRay, vec3 point, float radius, int i) {
    //Transform to compressed space
    vec3 vhat = getVhat(i);
    float gamma = getGamma(i);
    vec3 dparallel = customDot(worldRay, vhat) * vhat;
    vec3 dperpendicular = worldRay - dparallel;
    worldRay = gamma * dparallel + dperpendicular;

    vec3 oc = - point;
    vec3 ocparallel = customDot(oc, vhat) * vhat;
    vec3 ocperp = oc - ocparallel;
    oc = gamma * ocparallel + ocperp;

    //intersect
    float c = customDot(worldRay, worldRay);
    float b = 2 * customDot(oc, worldRay);
    float a = customDot(oc, oc) - radius * radius;

    float discriminant = b*b - 4*a*c;
    if (discriminant < 0) {return vec3(9999999, 0,0);} //no hit :(

    float sqrt_disc = sqrt(discriminant);
    float t1 = (-b - sqrt_disc) / (2*a);
    float t2 = (-b + sqrt_disc) / (2*a);
    float unmodified_dist = -1000000;
    if (t1 >= 0) {unmodified_dist = t1;}
    if (t2 >= 0 && t2 < unmodified_dist) {unmodified_dist = t2;}

    if (unmodified_dist < -1) {return vec3(9999999, 0,0);} //no hit :(

    vec3 intersection_point = oc + unmodified_dist * worldRay;
    
    //Untransform
    vec3 intparallel = customDot(intersection_point, vhat) * vhat;
    vec3 intperpendicular = intersection_point - intparallel;
    vec3 untransformed = intparallel / gamma + intperpendicular;
    return point + untransformed;
}

vec3 convert_ray_velocity(vec3 star_velocity, vec3 ray_velocity)
{
    //Ray velocity w/respect to stationary
    vec3 v = vec3(1,0,0);
    if (length(u_cameravelocity) > 1e-10)
    {
        v = u_cameravelocity / length(u_cameravelocity);
    }
    float rayvelparallel = dot(ray_velocity, v);
    float relativeparalelvel = (rayvelparallel - length(u_cameravelocity)) / (1 - (rayvelparallel * length(u_cameravelocity))/(u_lightspeed * u_lightspeed));
    vec3 rayvelperp = ray_velocity - rayvelparallel * v;
    float gammav = 1 / sqrt(1 - (dot(u_cameravelocity, u_cameravelocity) / (u_lightspeed * u_lightspeed)));
    vec3 relativeperpvel = rayvelperp / (gammav * (1 - (rayvelparallel * length(u_cameravelocity))/(u_lightspeed * u_lightspeed)));
    vec3 transform1 = relativeparalelvel * v + relativeperpvel;

    //Ray velocity w/respect to star
    v = vec3(1,0,0);
    if (length(star_velocity) > 1e-10)
    {
        v = star_velocity / length(star_velocity);
    }
    rayvelparallel = dot(transform1, v);
    relativeparalelvel = (rayvelparallel + length(star_velocity)) / (1 + (rayvelparallel * length(star_velocity)) / (u_lightspeed * u_lightspeed));
    rayvelperp = transform1 - rayvelparallel * v;
    gammav = 1 / sqrt(1 - (dot(star_velocity, star_velocity) / (u_lightspeed * u_lightspeed)));
    relativeperpvel = rayvelperp / (gammav * (1 + (rayvelparallel * length(star_velocity))/(u_lightspeed * u_lightspeed)));
    return relativeparalelvel * v + relativeperpvel;
}

vec3 calculate_camera_position(vec3 star_position, vec3 star_velocity, vec3 ray_velocity, float time0, inout float outputtime)
{
    //Convert camera position from stationary reference frame to star
    vec3 relative_vector = u_cameraPos-star_position;
    vec3 star_hat = vec3(1,0,0);
    float deltatime = u_currentTime - time0;
    if (length(star_velocity) > 1e-10){
        star_hat = star_velocity / length(star_velocity);
    }
    float gamma = 1 / sqrt(1 - ((length(star_velocity)* length(star_velocity))/(u_lightspeed * u_lightspeed)));

    vec3 r_parallel = dot(relative_vector, star_hat) * star_hat;
    vec3 r_perp = relative_vector - r_parallel;
    vec3 transformed = gamma * (r_parallel - star_velocity * deltatime) + r_perp;

    outputtime = gamma * (deltatime - dot(star_velocity, relative_vector) / (u_lightspeed * u_lightspeed));
    return transformed;
}

vec3 transform_into_stationary_frame(vec3 point, vec3 start_pos, vec3 star_velocity, float time0, float star_time, inout float outputtime)
{
    //Convert from star frame to stationary reference frame
    vec3 relative_vector = point;
    vec3 star_hat = vec3(1,0,0);
    float deltatime = star_time;
    if (length(star_velocity) > 1e-10){
        star_hat = star_velocity / length(star_velocity);
    }
    float gamma = 1 / sqrt(1 - ((length(star_velocity)* length(star_velocity))/(u_lightspeed * u_lightspeed)));

    vec3 r_parallel = dot(relative_vector, star_hat) * star_hat;
    vec3 r_perp = relative_vector - r_parallel;
    vec3 transformed = start_pos + gamma * (r_parallel + star_velocity * deltatime) + r_perp;

    outputtime = gamma * (deltatime + dot(star_velocity, relative_vector) / (u_lightspeed * u_lightspeed)) + time0;
    return transformed;
}

float calculate_intersection_time(vec3 ray_velocity_transformed, vec3 ray_position_transformed, float radius) {
    //Make sure magnitude is c (the ray is literally light)
    ray_velocity_transformed = ray_velocity_transformed / length(ray_velocity_transformed) * u_lightspeed;
    //Solve: x*x - R^2 + (2x * v) t + (v * v) t^2

    float c = dot(ray_position_transformed, ray_position_transformed) - radius * radius;
    float b = dot(2 * ray_position_transformed, ray_velocity_transformed);
    float a = dot(ray_velocity_transformed, ray_velocity_transformed);

    float discriminant = b*b - 4.0*a*c;
    if (discriminant < 0.0)
        return -1.0;
    float sqrtD = sqrt(discriminant);

    float t1 = (-b - sqrtD) / (2.0*a);
    float t2 = (-b + sqrtD) / (2.0*a);
    if (t1 >= 0.0 && t2 >= 0.0)
        return min(t1, t2);
    if (t1 >= 0.0)
        return t1;
    if (t2 >= 0.0)
        return t2;
    return -1.0;
}

void main() {
    //Convert vertical FOV to radians
    float fovRadians = radians(60);
    float tanHalfFov = tan(fovRadians / 2.0);
    
    //Get position values normalized between -1 and 1 accounting for aspect ratio
    vec2 pixelPos = gl_FragCoord.xy;
    pixelPos[0] = pixelPos[0] / u_screenWidth;
    pixelPos[1] = pixelPos[1] / u_screenHeight;
    pixelPos = pixelPos * 2 - 1;
    pixelPos[0] = pixelPos[0] * (u_screenWidth / u_screenHeight);
    pixelPos = pixelPos * tanHalfFov;

    //create the local ray and transform it into world ray
    vec3 localRay = vec3(pixelPos[0], pixelPos[1], 1);
    vec3 worldRay = u_rotation_matrix * localRay;
    worldRay = customNormalize(worldRay);

    //Calculate intersection with points (constant time snapshot)
    // bool intersected = true;
    // float closest_dist = 999999;
    // int closest_index = -1;
    // vec3 closest_center = getPoint(0);
    // vec3 closest_intersection = getPoint(0);
    // for (int i = 0; i < u_pointCount; i++) {
    //    vec3 inter = calculate_intersection(worldRay, getPoint(i), getRadius(i), i);
    //    float dist = length(inter - u_cameraPos);
    //    if (closest_dist > dist) {closest_dist = dist; closest_center = getPoint(i); closest_index = i; closest_intersection = inter;}
    // }
    // if (closest_dist < 999999){
    //    vec3 vhat = getVhat(closest_index);
    //    float gamma = getGamma(closest_index);
    //    vec3 r = closest_intersection - closest_center;
    //    vec3 rparallel = customDot(r, vhat) * vhat;
    //    vec3 rperp = r - rparallel;
    //    vec3 normal = rperp + rparallel / (gamma * gamma);
    //    normal = customNormalize(normal);
        
    //    vec3 lightDir = customNormalize(vec3(1.0, 1.0, -1.0));
    //    float color = max(0.0, customDot(normal, lightDir)) + 0.1;
        
    //    if (u_trakedStar != closest_index) { screen_color = vec4(color,color,color,1);}
    //    else { screen_color = vec4(color,0,0,1);}
    // } else {screen_color = vec4(0, 0, 0, 1);}

    //Calculate intersection with points (retarded time)
    float first_hit_time = -1.0;
    int intersection_index = -1;
    vec3 closest_intersection = vec3(0,0,0);
    vec3 closest_center = vec3(0,0,0);
    vec3 intersection_local = vec3(0,0,0);
    for (int i = 0; i < u_numSegments; i++){
        //Unpack textures
        vec4 positionb = texelFetch(u_position_worldlines, i);
        vec4 velocityb = texelFetch(u_velocity_worldlines, i);
        vec4 metab = texelFetch(u_metadata_worldlines, i);

        vec3 start_pos = vec3(positionb.x, positionb.y, positionb.z);
        vec3 velocity = vec3(velocityb.x, velocityb.y, velocityb.z);
        float start_time = positionb.w;
        float end_time = velocityb.w;
        float radius = metab.w;
        float starindex = metab.x;

        //transform into star space
        vec3 ray_velocity_transformed = convert_ray_velocity(velocity, worldRay * u_lightspeed);
        float transformed_starttime = 0;
        vec3 transformed_camerapos = calculate_camera_position(start_pos, velocity, worldRay * u_lightspeed,start_time, transformed_starttime);
        float deltatime = calculate_intersection_time(ray_velocity_transformed, transformed_camerapos, radius);
        if (deltatime != -1.0f)
        {
            float collision_time_starframe = transformed_starttime - deltatime;
            //transform back
            float speed = length(velocity);
            float gamma = 1.0 / sqrt(1.0 - (speed * speed / (u_lightspeed * u_lightspeed)));
            float segment_duration = -1.0;
            if (end_time != -1.0)
            {
                segment_duration = (end_time - start_time) / gamma;
            }
            if (collision_time_starframe < 0.0)
                continue;

            if (segment_duration >= 0.0 &&
                collision_time_starframe > segment_duration + 1e-6)
                continue;

            vec3 hit_local = ray_velocity_transformed * deltatime + transformed_camerapos;
            float hit_time_stationary = 0.0;
            vec3 hit_stationary = transform_into_stationary_frame(hit_local, start_pos, velocity, start_time, collision_time_starframe, hit_time_stationary);
            float travel_time = u_currentTime - hit_time_stationary;

            if (travel_time >= 0.0 && (travel_time < first_hit_time || first_hit_time < 0.0))
            {
                first_hit_time = travel_time;
                intersection_local = hit_local;
                float temp = 0.0;
                closest_center = transform_into_stationary_frame(vec3(0,0,0), start_pos, velocity, start_time, collision_time_starframe, temp);
                closest_intersection = hit_stationary;
                intersection_index = int(starindex);
            }
        }
    }
    if (first_hit_time != -1.0) {
        vec3 normal = (closest_intersection - closest_center) / length(closest_intersection - closest_center);
        vec3 lightDir = customNormalize(vec3(1.0, 1.0, -1.0));
        float color = max(0.0, customDot(normal, lightDir));
        float squaresize = 0.5;
        vec3 temp = normalize(intersection_local);
        int checkerboard = (
            int(floor(temp.x / squaresize)) +
            int(floor(temp.y / squaresize)) +
            int(floor(temp.z / squaresize))
        ) % 2;

        if (checkerboard < 0) checkerboard += 2;
        color = float(checkerboard) * 0.8 + 0.1;
        if (u_trakedStar != intersection_index) { screen_color = vec4(color,color,color,1);}
        else { screen_color = vec4(color,0,0,1);}
    } 
    else {screen_color = vec4(0,0,0,1);}
}