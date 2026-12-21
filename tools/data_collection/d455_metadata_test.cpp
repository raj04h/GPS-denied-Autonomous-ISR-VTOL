#include <librealsense2/rs.hpp>
#include <iostream>
#include <iomanip>
#include <chrono>
#include <thread>

void inspect(const char* name, const rs2::video_frame& frame)
{
    std::cout << "\n[" << name << "]"
              << " frame=" << frame.get_frame_number()
              << " timestamp_ms=" << std::fixed
              << std::setprecision(3) << frame.get_timestamp()
              << " domain=" << frame.get_frame_timestamp_domain()
              << "\n";

    const rs2_frame_metadata_value fields[] = {
        RS2_FRAME_METADATA_SENSOR_TIMESTAMP,
        RS2_FRAME_METADATA_FRAME_TIMESTAMP,
        RS2_FRAME_METADATA_ACTUAL_EXPOSURE
    };

    const char* labels[] = {
        "SENSOR_TIMESTAMP",
        "FRAME_TIMESTAMP",
        "ACTUAL_EXPOSURE"
    };

    for (int i = 0; i < 3; ++i) {
        bool supported = frame.supports_frame_metadata(fields[i]);
        std::cout << "  " << labels[i] << ": ";

        if (supported)
            std::cout << frame.get_frame_metadata(fields[i]);
        else
            std::cout << "NOT SUPPORTED";

        std::cout << "\n";
    }
}

int main()
{
    try {
        rs2::context ctx;
        auto devices = ctx.query_devices();

        if (devices.size() == 0) {
            std::cerr << "No RealSense device detected\n";
            return 1;
        }

        std::cout << "Device: "
                  << devices[0].get_info(RS2_CAMERA_INFO_NAME) << "\n";
        std::cout << "Serial: "
                  << devices[0].get_info(RS2_CAMERA_INFO_SERIAL_NUMBER) << "\n";
        std::cout << "SDK: " << RS2_API_VERSION_STR << "\n";

        rs2::pipeline pipe(ctx);
        rs2::config cfg;

        cfg.enable_device(
            devices[0].get_info(RS2_CAMERA_INFO_SERIAL_NUMBER));

        cfg.enable_stream(RS2_STREAM_COLOR);
        cfg.enable_stream(RS2_STREAM_DEPTH);

        auto profile = pipe.start(cfg);

        std::cout << "\nCapturing 30 frame sets...\n";

        int count = 0;
        while (count < 30) {
            auto frames = pipe.wait_for_frames();

            auto color = frames.get_color_frame();
            auto depth = frames.get_depth_frame();

            if (color && depth) {
                std::cout << "\n========== FRAME SET "
                          << ++count << " ==========\n";

                inspect("RGB", color);
                inspect("DEPTH", depth);
            }
        }

        pipe.stop();
        return 0;
    }
    catch (const rs2::error& e) {
        std::cerr << "RealSense error: " << e.what()
                  << "\nFunction: " << e.get_failed_function()
                  << "\nArguments: " << e.get_failed_args() << "\n";
        return 2;
    }
    catch (const std::exception& e) {
        std::cerr << "Error: " << e.what() << "\n";
        return 3;
    }
}
