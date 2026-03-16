<?php
/**
 * Plugin Name: Sample Plugin
 */

// WordPress action hook
add_action('init', 'my_plugin_init');

function my_plugin_init() {
    // Plugin initialization
}

// WordPress filter hook
add_filter('the_content', 'my_content_filter');

function my_content_filter($content) {
    return $content;
}

// WordPress shortcode
add_shortcode('my_shortcode', 'my_shortcode_handler');

function my_shortcode_handler($atts) {
    return '<div>Shortcode content</div>';
}

// WordPress REST API route
add_action('rest_api_init', function() {
    register_rest_route('myplugin/v1', '/endpoint', array(
        'methods' => 'GET',
        'callback' => 'my_rest_handler',
    ));
});

function my_rest_handler() {
    return new WP_REST_Response(['data' => 'value'], 200);
}

