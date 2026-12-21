#include <librealsense2/rs.hpp>
#include <iostream>
#include <iomanip>

int main() {
    try {
        rs2::context ctx;
        auto devices = ctx.query_devices();

        if (devices.size() == 0) {
            std::cerr << "ERROR: No RealSense device detected\n";
            return 1;
        }

        for (auto dev : devices) {
            std::cout << "Device: "
                      << dev.get_info(RS2_CAMERA_INFO_NAME) << '\n';
            std::cout << "Serial: "
                      << dev.get_info(RS2_CAMERA_INFO_SERIAL_NUMBER) << '\n';

            bool found = false;

            for (auto sensor : dev.query_sensors()) {
                if (sensor.is<rs2::depth_sensor>()) {
                    auto depth = sensor.as<rs2::depth_sensor>();
                    std::cout << std::setprecision(10)
                              << "Active depth scale: "
                              << depth.get_depth_scale()
                              << " metres per unit\n";
                    found = true;
                }
            }

            if (!found) {
                std::cerr << "ERROR: No depth sensor found\n";
                return 2;
            }
        }
    } catch (const rs2::error &e) {
        std::cerr << "RealSense SDK error: " << e.what() << '\n';
        return 3;
    } catch (const std::exception &e) {
        std::cerr << "Error: " << e.what() << '\n';
        return 4;
    }

    return 0;
}
