/*
 * WiFi-Sense Mobile App
 * Flutter-based mobile interface for WiFi-Sense activity monitoring
 * 
 * Features:
 * - Real-time activity monitoring
 * - Device management
 * - Fall detection alerts
 * - Activity history and analytics
 * - Device configuration
 */

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';
import 'dart:async';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:fl_chart/fl_chart.dart';

void main() {
  runApp(WiFiSenseApp());
}

class WiFiSenseApp extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'WiFi-Sense',
      theme: ThemeData(
        primarySwatch: Colors.blue,
        visualDensity: VisualDensity.adaptivePlatformDensity,
      ),
      home: MainPage(),
    );
  }
}

class MainPage extends StatefulWidget {
  @override
  _MainPageState createState() => _MainPageState();
}

class _MainPageState extends State<MainPage> {
  int _currentIndex = 0;
  final List<Widget> _pages = [
    DashboardPage(),
    DevicesPage(),
    ActivityHistoryPage(),
    AlertsPage(),
    SettingsPage(),
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: _pages[_currentIndex],
      bottomNavigationBar: BottomNavigationBar(
        type: BottomNavigationBarType.fixed,
        currentIndex: _currentIndex,
        onTap: (index) {
          setState(() {
            _currentIndex = index;
          });
        },
        items: [
          BottomNavigationBarItem(
            icon: Icon(Icons.dashboard),
            label: 'Dashboard',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.devices),
            label: 'Devices',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.history),
            label: 'History',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.warning),
            label: 'Alerts',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.settings),
            label: 'Settings',
          ),
        ],
      ),
    );
  }
}

class DashboardPage extends StatefulWidget {
  @override
  _DashboardPageState createState() => _DashboardPageState();
}

class _DashboardPageState extends State<DashboardPage> {
  List<dynamic> devices = [];
  List<dynamic> recentActivities = [];
  Timer? _refreshTimer;
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadDashboard();
    _startAutoRefresh();
  }

  @override
  void dispose() {
    _refreshTimer?.cancel();
    super.dispose();
  }

  void _startAutoRefresh() {
    _refreshTimer = Timer.periodic(Duration(seconds: 5), (timer) {
      _loadDashboard();
    });
  }

  Future<void> _loadDashboard() async {
    try {
      // PLACEHOLDER: Replace with actual API endpoint
      final String apiUrl = 'https://your-api-server.com/api/v1/status';
      
      final response = await http.get(Uri.parse(apiUrl));
      
      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        
        setState(() {
          devices = data['devices'] ?? [];
          recentActivities = data['recent_activities'] ?? [];
          _isLoading = false;
        });
      } else {
        throw Exception('Failed to load dashboard');
      }
    } catch (e) {
      print('Error loading dashboard: $e');
      
      // Mock data for testing
      setState(() {
        devices = [
          {
            'device_id': 'esp32_001',
            'device_name': 'Living Room Sensor',
            'location': 'Living Room',
            'status': 'online',
            'last_seen': DateTime.now().toIso8601String(),
          },
          {
            'device_id': 'esp32_002',
            'device_name': 'Bedroom Sensor',
            'location': 'Bedroom',
            'status': 'online',
            'last_seen': DateTime.now().toIso8601String(),
          },
        ];
        recentActivities = [
          {
            'timestamp': DateTime.now().toIso8601String(),
            'device_name': 'Living Room Sensor',
            'activity': 'walk',
            'confidence': 0.92,
          },
          {
            'timestamp': DateTime.now().subtract(Duration(minutes: 5)).toIso8601String(),
            'device_name': 'Bedroom Sensor',
            'activity': 'clean',
            'confidence': 0.85,
          },
        ];
        _isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('WiFi-Sense Dashboard'),
        actions: [
          IconButton(
            icon: Icon(Icons.refresh),
            onPressed: _loadDashboard,
          ),
        ],
      ),
      body: _isLoading
          ? Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _loadDashboard,
              child: ListView(
                padding: EdgeInsets.all(16.0),
                children: [
                  _buildStatusCard(),
                  SizedBox(height: 16),
                  _buildDevicesCard(),
                  SizedBox(height: 16),
                  _buildRecentActivitiesCard(),
                ],
              ),
            ),
    );
  }

  Widget _buildStatusCard() {
    int onlineDevices = devices.where((d) => d['status'] == 'online').length;
    int totalDevices = devices.length;

    return Card(
      child: Padding(
        padding: EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'System Status',
              style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
            ),
            SizedBox(height: 8),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                _buildStatusItem('Online Devices', '$onlineDevices/$totalDevices', Colors.green),
                _buildStatusItem('Recent Activities', '${recentActivities.length}', Colors.blue),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStatusItem(String label, String value, Color color) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          value,
          style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold, color: color),
        ),
        Text(
          label,
          style: TextStyle(fontSize: 14, color: Colors.grey[600]),
        ),
      ],
    );
  }

  Widget _buildDevicesCard() {
    return Card(
      child: Padding(
        padding: EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Devices',
              style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
            ),
            SizedBox(height: 8),
            ...devices.map((device) => _buildDeviceItem(device)).toList(),
          ],
        ),
      ),
    );
  }

  Widget _buildDeviceItem(Map<String, dynamic> device) {
    bool isOnline = device['status'] == 'online';
    
    return ListTile(
      leading: Icon(
        Icons.sensors,
        color: isOnline ? Colors.green : Colors.red,
      ),
      title: Text(device['device_name']),
      subtitle: Text(device['location']),
      trailing: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(
            isOnline ? Icons.circle : Icons.circle_outlined,
            color: isOnline ? Colors.green : Colors.red,
            size: 12,
          ),
          Text(
            isOnline ? 'Online' : 'Offline',
            style: TextStyle(
              fontSize: 12,
              color: isOnline ? Colors.green : Colors.red,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildRecentActivitiesCard() {
    return Card(
      child: Padding(
        padding: EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Recent Activities',
              style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
            ),
            SizedBox(height: 8),
            ...recentActivities.take(5).map((activity) => _buildActivityItem(activity)).toList(),
            if (recentActivities.length > 5)
              TextButton(
                onPressed: () {
                  // Navigate to full activity history
                },
                child: Text('View All'),
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildActivityItem(Map<String, dynamic> activity) {
    DateTime timestamp = DateTime.parse(activity['timestamp']);
    String timeAgo = _getTimeAgo(timestamp);
    
    return ListTile(
      leading: _getActivityIcon(activity['activity']),
      title: Text(
        activity['activity'].toString().toUpperCase(),
        style: TextStyle(fontWeight: FontWeight.w500),
      ),
      subtitle: Text('${activity['device_name']} • $timeAgo'),
      trailing: Container(
        padding: EdgeInsets.symmetric(horizontal: 8, vertical: 4),
        decoration: BoxDecoration(
          color: _getConfidenceColor(activity['confidence']),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Text(
          '${(activity['confidence'] * 100).toInt()}%',
          style: TextStyle(color: Colors.white, fontSize: 12),
        ),
      ),
    );
  }

  Icon _getActivityIcon(String activity) {
    switch (activity.toLowerCase()) {
      case 'walk':
        return Icon(Icons.directions_walk, color: Colors.blue);
      case 'run':
        return Icon(Icons.directions_run, color: Colors.orange);
      case 'fall':
        return Icon(Icons.warning, color: Colors.red);
      case 'clean':
        return Icon(Icons.cleaning_services, color: Colors.green);
      case 'box':
        return Icon(Icons.sports_martial_arts, color: Colors.purple);
      case 'circle':
        return Icon(Icons.circle, color: Colors.teal);
      default:
        return Icon(Icons.help, color: Colors.grey);
    }
  }

  Color _getConfidenceColor(double confidence) {
    if (confidence >= 0.8) return Colors.green;
    if (confidence >= 0.6) return Colors.orange;
    return Colors.red;
  }

  String _getTimeAgo(DateTime timestamp) {
    Duration diff = DateTime.now().difference(timestamp);
    
    if (diff.inMinutes < 1) {
      return 'Just now';
    } else if (diff.inMinutes < 60) {
      return '${diff.inMinutes}m ago';
    } else if (diff.inHours < 24) {
      return '${diff.inHours}h ago';
    } else {
      return '${diff.inDays}d ago';
    }
  }
}

class DevicesPage extends StatefulWidget {
  @override
  _DevicesPageState createState() => _DevicesPageState();
}

class _DevicesPageState extends State<DevicesPage> {
  List<dynamic> devices = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadDevices();
  }

  Future<void> _loadDevices() async {
    try {
      // PLACEHOLDER: Replace with actual API endpoint
      final String apiUrl = 'https://your-api-server.com/api/v1/mobile/devices';
      
      final response = await http.get(Uri.parse(apiUrl));
      
      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        
        setState(() {
          devices = data['devices'] ?? [];
          _isLoading = false;
        });
      } else {
        throw Exception('Failed to load devices');
      }
    } catch (e) {
      print('Error loading devices: $e');
      
      // Mock data for testing
      setState(() {
        devices = [
          {
            'device_id': 'esp32_001',
            'device_name': 'Living Room Sensor',
            'location': 'Living Room',
            'online': true,
            'last_seen': DateTime.now().toIso8601String(),
          },
          {
            'device_id': 'esp32_002',
            'device_name': 'Bedroom Sensor',
            'location': 'Bedroom',
            'online': true,
            'last_seen': DateTime.now().toIso8601String(),
          },
          {
            'device_id': 'esp32_003',
            'device_name': 'Kitchen Sensor',
            'location': 'Kitchen',
            'online': false,
            'last_seen': DateTime.now().subtract(Duration(hours: 2)).toIso8601String(),
          },
        ];
        _isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('Devices'),
        actions: [
          IconButton(
            icon: Icon(Icons.add),
            onPressed: _showAddDeviceDialog,
          ),
        ],
      ),
      body: _isLoading
          ? Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _loadDevices,
              child: ListView.builder(
                padding: EdgeInsets.all(16.0),
                itemCount: devices.length,
                itemBuilder: (context, index) {
                  return _buildDeviceCard(devices[index]);
                },
              ),
            ),
    );
  }

  Widget _buildDeviceCard(Map<String, dynamic> device) {
    bool isOnline = device['online'] ?? false;
    
    return Card(
      margin: EdgeInsets.only(bottom: 16),
      child: ListTile(
        leading: Icon(
          Icons.sensors,
          color: isOnline ? Colors.green : Colors.red,
          size: 32,
        ),
        title: Text(
          device['device_name'],
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
        subtitle: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Location: ${device['location']}'),
            Text('ID: ${device['device_id']}'),
            Text('Status: ${isOnline ? 'Online' : 'Offline'}'),
          ],
        ),
        trailing: PopupMenuButton<String>(
          onSelected: (value) {
            switch (value) {
              case 'configure':
                _showDeviceConfig(device);
                break;
              case 'analytics':
                _showDeviceAnalytics(device);
                break;
              case 'remove':
                _showRemoveDeviceDialog(device);
                break;
            }
          },
          itemBuilder: (BuildContext context) => [
            PopupMenuItem(
              value: 'configure',
              child: ListTile(
                leading: Icon(Icons.settings),
                title: Text('Configure'),
              ),
            ),
            PopupMenuItem(
              value: 'analytics',
              child: ListTile(
                leading: Icon(Icons.analytics),
                title: Text('Analytics'),
              ),
            ),
            PopupMenuItem(
              value: 'remove',
              child: ListTile(
                leading: Icon(Icons.delete),
                title: Text('Remove'),
              ),
            ),
          ],
        ),
      ),
    );
  }

  void _showAddDeviceDialog() {
    showDialog(
      context: context,
      builder: (BuildContext context) {
        return AlertDialog(
          title: Text('Add New Device'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                decoration: InputDecoration(labelText: 'Device Name'),
              ),
              TextField(
                decoration: InputDecoration(labelText: 'Location'),
              ),
              TextField(
                decoration: InputDecoration(labelText: 'Device ID'),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(context).pop(),
              child: Text('Cancel'),
            ),
            TextButton(
              onPressed: () {
                // PLACEHOLDER: Implement device registration
                Navigator.of(context).pop();
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(content: Text('Device registration not implemented')),
                );
              },
              child: Text('Add'),
            ),
          ],
        );
      },
    );
  }

  void _showDeviceConfig(Map<String, dynamic> device) {
    showDialog(
      context: context,
      builder: (BuildContext context) {
        return AlertDialog(
          title: Text('Configure ${device['device_name']}'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              ListTile(
                title: Text('Confidence Threshold'),
                subtitle: Slider(
                  value: 0.7,
                  onChanged: (value) {
                    // PLACEHOLDER: Update device configuration
                  },
                ),
              ),
              ListTile(
                title: Text('Inference Interval'),
                subtitle: Text('100ms'),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(context).pop(),
              child: Text('Cancel'),
            ),
            TextButton(
              onPressed: () {
                Navigator.of(context).pop();
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(content: Text('Configuration updated')),
                );
              },
              child: Text('Save'),
            ),
          ],
        );
      },
    );
  }

  void _showDeviceAnalytics(Map<String, dynamic> device) {
    // PLACEHOLDER: Show analytics page
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Analytics for ${device['device_name']} - Not implemented')),
    );
  }

  void _showRemoveDeviceDialog(Map<String, dynamic> device) {
    showDialog(
      context: context,
      builder: (BuildContext context) {
        return AlertDialog(
          title: Text('Remove Device'),
          content: Text('Are you sure you want to remove ${device['device_name']}?'),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(context).pop(),
              child: Text('Cancel'),
            ),
            TextButton(
              onPressed: () {
                Navigator.of(context).pop();
                setState(() {
                  devices.removeWhere((d) => d['device_id'] == device['device_id']);
                });
              },
              child: Text('Remove'),
            ),
          ],
        );
      },
    );
  }
}

// Placeholder implementations for other pages
class ActivityHistoryPage extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('Activity History')),
      body: Center(
        child: Text('Activity History - Not implemented'),
      ),
    );
  }
}

class AlertsPage extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('Alerts')),
      body: Center(
        child: Text('Alerts - Not implemented'),
      ),
    );
  }
}

class SettingsPage extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('Settings')),
      body: Center(
        child: Text('Settings - Not implemented'),
      ),
    );
  }
}

/*
 * PLACEHOLDERS DOCUMENTED:
 * 
 * 1. API Endpoints (Lines 93, 282):
 *    - Replace 'https://your-api-server.com' with actual server URL
 *    - Implement proper error handling for network requests
 * 
 * 2. Authentication (Missing):
 *    - No authentication implemented
 *    - Should add login/logout functionality
 *    - Should store and use API tokens
 * 
 * 3. Device Registration (Line 451):
 *    - Add device dialog not fully implemented
 *    - Should validate device ID format
 *    - Should handle registration errors
 * 
 * 4. Device Configuration (Line 469):
 *    - Configuration changes not implemented
 *    - Should send updates to API server
 *    - Should validate configuration values
 * 
 * 5. Analytics Page (Line 497):
 *    - Analytics visualization not implemented
 *    - Should show charts and graphs
 *    - Should allow date range selection
 * 
 * 6. Activity History Page (Line 531):
 *    - Complete implementation needed
 *    - Should show filterable activity list
 *    - Should support pagination
 * 
 * 7. Alerts Page (Line 541):
 *    - Alert management not implemented
 *    - Should show fall detection alerts
 *    - Should allow alert acknowledgment
 * 
 * 8. Settings Page (Line 551):
 *    - User settings not implemented
 *    - Should include notification preferences
 *    - Should allow API server configuration
 * 
 * 9. Real-time Updates (Missing):
 *    - No WebSocket or push notifications
 *    - Should implement real-time activity updates
 *    - Should show live device status
 * 
 * 10. Offline Mode (Missing):
 *     - No offline data storage
 *     - Should cache recent activities
 *     - Should handle network errors gracefully
 */ 